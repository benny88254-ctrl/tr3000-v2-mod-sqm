# TR3000 v2 mod SQM 定制构建草案

**状态：尚未在线编译，没有固件成品，未刷写路由器。此目录不能直接上传路由器升级。**

此方案基于官方 OpenWrt 25.12 分支固定提交，移植 Kwrt 原有 `cudy,tr3000-v2-mod` 板型；不是当前 Kwrt 官方发布镜像。替换旧 Kwrt 属于后续单独的升级步骤。

目标包含中文 LuCI、SQM、CAKE、IFB、完整 tc、PassWall、Xray、HAProxy 和 ChinaDNS-NG。未将现有备份、订阅、账号或密码写入构建目录。未预设带宽或启用 SQM；成功升级后需要验证接口、代理迁移及实际吞吐，再配置和串行复测。

原设备定义来自 Kwrt 提交 `033598f429ab294208888dd0b1651e21e720fe30`，继承 TR3000 v1 的板级定义，原 UBI 偏移/大小为 `0x5c0000 / 0xe280000`。本方案保留这些值及 `cudy,tr3000-v2-mod` 标识，未借用普通 256MB 版本的 `0xe600000` 分区。仍需在生成后检查实际编译设备树，并由具备现场恢复条件的环境验证启动与升级。

本机约 5GB 可用空间，无运行中的 Linux 虚拟机，不能在当前磁盘条件下完成全量编译。准备的 GitHub Actions 工作流仅手动触发，仓库读取权限，不发布 Release、不发送消息、不读取路由器备份或凭据。使用私有仓库可能消耗账号的 Actions 额度，不能承诺免费。

`prepare.py` 会核对继承分区、加入独立设备配置，并补齐网络、预初始化和无线 MAC 规则。`build.sh` 下载固定版本源码，安装依赖并编译。`verify.py` 检查镜像型号、大小、载荷与必需软件包；任何检查失败都不会提供成功构建产物。静态检查通过不代表实机验证通过。

为避免再次丢失配套组件，构建产物同时保存该构建的软件包和版本记录。下载后应在本地保存；Actions 工件保留期为 14 天。跨 24.10 → 25.12 的软件包管理器和代理配置迁移尚未验证，不能直接整体恢复旧备份，更不能强制跳过型号检查刷写。

来源：
- https://github.com/kiddin9/Kwrt/tree/033598f429ab294208888dd0b1651e21e720fe30
- https://github.com/openwrt/openwrt/tree/b96479146011e778e634a4fb6dd27d1573aead4a
- https://github.com/Openwrt-Passwall/openwrt-passwall
- https://github.com/Openwrt-Passwall/openwrt-passwall-packages
