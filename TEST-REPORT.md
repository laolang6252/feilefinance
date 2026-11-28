# V1.0.3 候选测试报告

## 基线核对

- 源码 ZIP SHA-256 `21362e1c2605e738858a38ca47e26086c9eb2e17d2ad472227a1285c9534abb6`。
- 原始 FPK SHA-256 `733f6027ed7cba542ce7b5ee348c1e78bb1695e03005e6a843dd871e43c5af2f`。
- 外层包含 manifest、app.tgz、cmd、config 和两张 PNG。源码对应文件和解包后的运行文件字节一致，manifest 只多了生成的 app.tgz MD5 校验值。
- 原生脚本使用应用账号，网页经 Unix Socket 接入飞牛网关，开发 HTTP 默认 18099，MCP 默认关闭，监听候选为 127.0.0.1:38899。数据库为数据共享目录或 TRIM_PKGVAR/data 下的 feilefinance.db。附件 BLOB、账户、分类、流水、系统设置及 MCP Token 存在 SQLite。
- 原包的 upgrade_init 和 upgrade_callback 均为无操作脚本。原在线更新器用 VACUUM INTO，并在新运行程序无法启动时保留快照和回退程序。

## 本地通过

- Windows Node.js 24.22.3 的前后端 JavaScript 语法检查。
- 13 项 API 与 MCP 回归，覆盖分类、采购、货款、回收站恢复、账目统计、备份导出、MCP 鉴权和工具调用。
- 候选 FPK 的清单、图标、脚本权限、运行标记和 SHA-256。
- 原始 V1.0.2 FPK 中的更新器解析候选包。V1.0.3 更新器解析模拟空格填充和 CRLF 的清单。
- 原生备份脚本内嵌 SQLite 代码验证读出 WAL 中已提交的附件，快照通过快速检查，缺源数据库时失败。

## 待验证

- 本机 Python 缺少 AF_UNIX。Linux Actions 中执行网关、模拟在线切换、失败回退及模拟原生升级。
- 官方 fnpack 1.3.3 实产物格式和真实飞牛生命周期顺序、权限、失败中止以及 NAS 下载仍待验证。空格填充测试使用模拟清单。
- 运行程序回退使用现有启动器能力并保留备份。如需恢复数据库，按 DEVELOPMENT.md 停机恢复。
- 飞牛实机验收之前禁止创建正式版本标签。
