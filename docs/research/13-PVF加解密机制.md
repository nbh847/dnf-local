# PVF 加解密机制（2026-12-07 实测破解）

> 本研究解决了「为什么工具另存为会生成服务端无法启动的 PVF」以及「如何定点修改 PVF 而不重打包」。
> 全部基于本机 `S2A3-Modified/Script.pvf` 实证，路径与数值均已验证。

## 一句话结论

本项目 PVF 是老格式 GUID 头，加密是**每 4 字节 XOR 一个 CRC32 参数 + 循环右移 6 位**。已写出解密脚本，能精确解出目录树和任意文件明文，因此可做定点修改、绕开工具重打包。

## 文件结构

头部字段（小端序，偏移从 0 开始）：

| 偏移 | 类型 | 字段 | 本机实测值 |
| --- | --- | --- | --- |
| 0x00 | int32 | uuidLength | 36 |
| 0x04 | char[36] | UUID | `13ff9a94-0204-0410-845a-ceeffe637190` |
| 0x28 | int32 | fileVersion | 114546 |
| 0x2c | int32 | dirTreeLength | 17871752 |
| 0x30 | int32 | dirTreeCrc32 | `0xb46145ad`（解密 key） |
| 0x34 | int32 | headerFilesCount | 224573 |
| 0x38 | byte[] | 加密目录树 | 长度 dirTreeLength |
| 之后 | byte[] | 文件数据区 | 由目录树条目的 relativeOffset 定位 |

## 加密算法（关键）

```python
M = 0xffffffff
def ror(v, n): return ((v >> n) | (v << (32 - n))) & M

def decrypt_block(buf: bytearray, crc: int):
    # buf 长度必须是 4 的倍数，不足按 (len+3)&~3 补齐
    for i in range(0, len(buf), 4):
        v = int.from_bytes(buf[i:i+4], 'little')
        v = ror((v ^ crc) & M, 6)   # XOR key 后循环右移 6 位
        buf[i:i+4] = v.to_bytes(4, 'little')
```

要点：
- **本机实测 key 就是该块的 CRC32 字段**（目录树用 `dirTreeCrc32`，文件块用该条目的 `fileCrc32`），不是社区部分文档说的 `0x81A79011 ^ crc`。用 `0x81A79011 ^ crc` 解出来是乱码。
- 位移是循环右移 6 位（ROR6），等价于左移 26 位。
- 长度必须 4 字节对齐；文件真实长度非 4 倍数时，解密后截取前 `fileLength` 字节。
- 加密是逆运算：先 ROL6（循环左移 6 位）再 XOR crc。

## 目录树结构（解密后）

连续存放，每个条目：

```c
int32 fileNumber;
int32 pathLen;
char  path[pathLen];   // CP949 / GBK 编码，'/' 分隔
int32 fileLength;      // 解密后真实长度
uint32 fileCrc32;      // 该文件块的解密 key
int32 relativeOffset;  // 相对文件数据区起始(0x38 + dirTreeLength)的偏移
```

本机解密得到 224573 个条目，消耗 17871749 字节（dirTreeLength=17871752，差 3 字节 padding）。第一个条目是 `equipment/character/common/wrist/brac_2choro994.equ`。

## 目标文件实测

`etc/itemdropinfo_monster_hell.etc`：

- fileLength=1733，fileCrc32=`0xc91a9bcf`（3373964239），relativeOffset=135693600
- 文件数据区起始 = 56 + 17871752 = 17871808
- 实际块位置 = 17871808 + 135693600 = 153565408
- 按上述算法解密后得到明文：`[drop prob count]` + 韩文注释 + `924300` 等阈值，与工具 API 读出内容一致

## 为什么工具另存为会坏

pvfStudio2 另存为会**整包重打包**：重新压缩、重排数据区、改变索引区字节。实证：

- 内容层：224573 个文件逐个比对，只有目标改动不同，其余完全一致。
- 物理层：体积少 11.4 MB、字节级零个相同块、索引区全变。
- 服务端会算 PVF 的 CRC/fingerprint，重打包后物理校验不过，报 `Original town entry definitions are invalid` 且 `S2A3_HOST_FAILED core-exited-before-ready`。
- 空保存（只另存、不改动）同样失败，坐实是重打包本身的问题。

## 定点修改方案（下一步）

1. 解目录树，找到目标条目，拿到 fileCrc32 / relativeOffset。
2. 解密目标文件块 → 改明文里的阈值数字。
3. 重新计算新明文的 CRC32（标准 zlib.crc32），作为新 fileCrc32。
4. 用新 fileCrc32 加密改后的块（ROL6 + XOR crc），按 4 字节对齐写回原位置。
5. 更新目录树里该条目的 fileCrc32 字段——**目录树本身也要重新加密**，其 key 是 dirTreeCrc32；但改 fileCrc32 会改变目录树内容，dirTreeCrc32 字段是否需要同步更新待验证。

待解决问题：目录树里 fileCrc32 改了以后，`dirTreeCrc32`（头部 + 目录树解密 key）必须同步重算，否则整个目录树解不出来。需要确认 CRC32 的计算范围（是否就是解密后目录树全字节）并更新头部字段。这是定点修改的最后一道关卡。

## 参考来源

- similing4/pvf `chunk.md`：老格式 PVF 结构与加解密算法（社区逆向）
- 本机实测：字段值、key 变体、目录树解析、目标文件解密

## 相关文件

- 工具：`S2A3单机版/ReleasePvfStudio2/pvfStudio2.exe`
- 事故记录：`10-经济自循环合集概率提升改法.md`
- Web API：`12-pvfStudio2-Web-API.md`
