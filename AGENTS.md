# 绯乐财务记账 FEILE Finance

正式仓库 https://github.com/laolang6252/feilefinance 。应用标识 `feilefinance`。开始工作前先读本文件，检查本地 Git 状态、远端默认分支、标签和正式 Release。保留已有历史与安装包，禁止强推及复用正式版本号。

- `app/server/` 保存 Node.js 22、SQLite、网关、MCP 和运行程序更新逻辑。`app/www/` 保存前端。`app/ui/`、根目录 PNG、`cmd/`、`config/` 和 `manifest` 定义原生 FPK。保留橙白配色、紧凑布局、日历、导航、手机适配及现有记账业务。保留 MCP 接口、工具名称、配置及 Token。
- 真实数据库、WAL/SHM、凭证、密钥、配置、备份、日志和私人记录禁止提交。发布前核查代码及图片分发授权。测试只使用临时目录及合成数据。
- 数据目录沿用飞牛数据共享路径或 `TRIM_PKGVAR/data`。流水、分类、账户、附件、系统设置及 MCP Token 存在 SQLite。先做一致性备份并检查完整性，再升级。保留历史备份，禁止覆盖现有数据库或删除旧数据目录。
- 协议 1 运行更新只切换 server 和 www，旧启动器、原生脚本及图标继续由已安装 FPK 提供。数据库迁移必须能被上一个兼容运行版本读取。涉及不兼容结构或启动器变更时走原生升级，记录恢复步骤并验证。失败时恢复旧程序。需要恢复数据库时先停止应用并保留现场，避免丢失升级后的账目。
- GitHub 更新入口固定为 https://api.github.com/repos/laolang6252/feilefinance/releases/latest 。应用标识、目标版本、SHA-256 和包结构检查必须保留。禁止默认降级和并发切换。保留最小运行权限，日常记账不依赖 GitHub 网络。
- 运行 `python test-api.py`、`python test-gateway.py` 和 `python test-update.py`。网关及飞牛生命周期模拟使用 Linux。原生升级用 `python test-native-upgrade.py <旧 FPK> <新 FPK>`。用 `python build-fpk.py` 生成 FPK 和 SHA-256 文件，清单键保持无填充空格以兼容 V1.0.2。
- 提交前完成回归、更新 CHANGELOG 和版本号、检查 FPK。普通提交只运行业务与构建验证。用户确认飞牛实机安装、数据保留、在线升级和关键业务后，才允许推送对应版本标签触发发布。发布后检查最新版本接口和资产摘要。修复递增补丁号，功能递增次版本号，重大变更递增主版本号。
- 重大架构调整同步更新本文件。
