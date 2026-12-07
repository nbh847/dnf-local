# pvfStudio2 Web API（2026-12-07 实测）

> 本文记录工具内置的本地 HTTP API 的真实能力。此前误判「API 只有 ImportFile/ImportFiles」，实际接口多得多，特此更正并沉淀。
>
> 只读调查，未改动游戏文件。

## 发现经过

pvfStudio2 主界面有「Web API」按钮，点开显示「pvfStudio2 Web API」面板，原文说明：

> 打开 PVF 后，第三方工具可通过本地 HTTP 服务读取、修改和定位当前工作区。接口按 `docs\webAPI.md` 列出。

面板里是完整的接口清单（编号约 18+ 个，含示例请求/返回）。之前探测时只猜了 `/Api/PvfUtility/list|search|read|export` 等错误方法名，全部 404，才误以为 API 极简。**正确做法：直接点主界面「Web API」按钮看文档，不要猜端点。**

## 端口与地址

- 地址：`http://127.0.0.1:<端口>/Api/PvfUtility/<方法>`
- 端口按实例序号递增：第 1 个实例 27000、第 2 个 27001、第 3 个 27002……
- 工具底部状态栏显示当前「API 端口」，以它为准。
- 注意：端口 27000 同时是服务端 `host.json` 的 `AuthPort`，多开实例或同时启服务可能冲突。

## 已验证接口

| 方法 | HTTP | 参数 | 功能与实测结果 |
| --- | --- | --- | --- |
| `getFileList` | GET | 无 | 返回 PVF 内**全部文件路径**列表。实测领主粉版返回 224573 条，一次约 1 秒。 |
| `getFileContent` | GET | query `filePath` | 返回文件文本内容（JSON 字段 `Data`）。实测读到 `etc/itemdropinfo_monster_hell.etc`，韩文注释原样返回，未做繁简转换。 |
| `fileIsExists` | GET | query `filePath` | 判断文件是否存在，返回 `{"IsError":false,"Msg":null}` 形态。 |
| `getFileData` | GET | query `filePath` | 接口存在，但对 `.etc` 报 `Script magic is invalid`（ErrorId 17），推测只对编译型脚本有效。 |
| `filesToIconBase64` | POST | JSON 数组 | 文件图标转 base64，只返回本次成功解码的路径。 |
| `ImportFile` | POST | query `filePath` | 把磁盘 PVF 导入工作区。参数放 JSON body 读不到，必须走 query string。 |
| `ImportFiles` | POST | JSON 数组 `[{"FilePath":"...","FileContent":"..."}]` | 批量导入文件内容到工作区。 |

调用示例：

```python
import urllib.request, urllib.parse, json
base = 'http://127.0.0.1:27002'
url = base + '/Api/PvfUtility/getFileContent?' + urllib.parse.urlencode(
    {'filePath': 'etc/itemdropinfo_monster_hell.etc'})
data = json.loads(urllib.request.urlopen(url, timeout=5).read().decode('utf-8'))['Data']
```

## 重要限制（关键）

- **没有「保存 / 导出 PVF 到磁盘」的 API**。所有修改类接口只改内存工作区，最终写盘必须走 UI「另存为」。
- UI「另存为」会**整包重打包**，已证实会破坏内容：概率提升版写盘后服务端启动报 `Original town entry definitions are invalid`，而原始领主粉版正常。文件数一致、GUID 一致、索引字段一致，但字节级零个相同块、体积少 11.4 MB。
- 所以：**API 适合只读比对与定位，不能替代安全的 PVF 写回。**

## 与「Squirrel API 管理器」的区别

两者同名带「API」但完全无关：

- **Web API**：本文的本地 HTTP 接口，用于读写当前 PVF 工作区。
- **注释 → Squirrel API 管理器**：1166 条游戏脚本函数注释库（源 `data/db/nut-api-comments.db` 的 `nut_api` 表），给写 `.nut` 脚本做补全用，跟 HTTP 无关。清单已导出到 `11-Squirrel-API清单.md`。

## 用途建议

- 读取 PVF 内任意文件做内容比对，无需走 UI 导出。
- `getFileList` 可一次性拿到完整文件清单，用于判断两份 PVF 是否同源。
- 修改类接口只改内存，不能作为「安全回写 PVF」的手段。

## 相关文件

- 工具：`S2A3单机版/ReleasePvfStudio2/pvfStudio2.exe`
- 概率改法与重打包事故：`10-经济自循环合集概率提升改法.md`
- Squirrel API 清单：`11-Squirrel-API清单.md`

## 实测案例：用 API 定位重打包差异（2026-12-07）

用 `getFileList` + `getFileContent` 对「原始领主粉版」（27002）与「重打包概率提升版」（27003）做全量内容比对：

| 目录 | 文件数 | 内容差异 |
| --- | --- | --- |
| etc/ | 272 | 1（仅 `itemdropinfo_monster_hell.etc`，即目标改动） |
| monster/ | 32787 | 0 |
| dungeon/ | 247 | 0 |
| quest/ | 3333 | 0 |
| town/ | 23 | 0 |
| stackable/ | 11532 | 0 |
| equipment/ | 123606 | 0 |

文件列表 224573 条完全一致。**结论：另存为重打包没有改动任何 PVF 文件内容（文本层），只有目标文件不同。**

因此对「服务端启动失败」的判断再次修正：不是文件内容被改坏，而是重打包改变了 PVF 的物理结构（索引区字节全变、体积少 11.4 MB），触发了服务端基于 CRC/fingerprint 的某种校验（日志中有 `difficulty resource content verified`、`fingerprint=%016llX`、`CRC-veri...`）。

`getFileContent` 返回反编译后的文本，文本一致不代表底层二进制/编译状态一致——这是本次诊断的关键教训。
