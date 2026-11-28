# V1.0.3 开发、安装与验证

## 本地构建

使用 Node.js 22.16.0 和 Python 3.12.10。运行 `python build-fpk.py`，在 `dist/` 获取 FPK 和 SHA-256 文件。构建器从显式文件列表打包，生成 USTAR 和无填充空格的清单，与 V1.0.2 在线更新器的读取要求一致。旧版 `build-fpk.sh` 属于历史构建入口。

在干净的测试目录启动 `node app/server/server.js --dev-user test --data-dir <临时目录> --port 18097`，然后运行 `python test-api.py`。Linux 下按 Actions 工作流设置 `FEILE_BASELINE` 并运行网关、在线切换和原生升级模拟。运行 `python test-fpk.py` 核对包结构和摘要。

## 飞牛 NAS 验收

1. 在测试 NAS 准备已安装的 V1.0.2，录入合成账目、分类、账户和图片，启用 MCP。用设置页导出 SQLite 备份并单独保管。
2. 校验测试 FPK 的 SHA-256。通过应用中心手动覆盖安装 V1.0.3，保留现有应用和数据目录。
3. 核对系统更新页运行版本、应用中心版本、旧账目、附件、自定义分类、账户与 MCP 是否保留，并核对数据目录 `update-backups/native-before-*.db` 存在且 `PRAGMA quick_check` 为 `ok`。在独立测试环境核对备份不可写时升级中止。
4. 使用保留的 V1.0.2 测试实例验证在线更新。正式 Latest 保持原状，发布前的在线切换应使用隔离测试服务模拟 Releases 响应。在线切换仅更新运行程序，应用中心版本和原生钩子随 FPK 安装更新。
5. 若需要恢复，先停止应用并完整保留现有数据库及其 WAL/SHM，再在停机状态使用经完整性检查的快照恢复，保持文件所有权。回退数据库会丢失快照后的变更，恢复前核对记录。在线试运行失败时启动器恢复旧运行程序并保留升级快照。

## 发布

实机验收通过后才推送 `v1.0.3` 标签，Actions 会在校验通过后上传 FPK 和摘要并验证 Latest 接口。备用路径可用 GitHub CLI 创建草稿，上传两个资产，核对 SHA-256 后发布。现有 Release 和资产应保留。
