# Hermes Magpie Provider

在 Hermes Desktop 的模型菜单里，给每个具体模型显示它来自 Magpie 的哪个上游供应商。

同一个模型名可能同时出现在多个供应商下，例如：

- `workbuddy/deepseek-v4.1-flash`
- `dumate/deepseek-v41-flash`
- `intern-inkstone/deepseek-v4.1-flash-1017`

Hermes 自带界面只显示模型名，供应商前缀被藏起来了。这个插件在每一行末尾加一个徽标，直接显示 `WorkBuddy`、`百度搭子 DuMate`、`书生·端砚` 这类供应商名称，所以不会再选错。

路由行（`group/*`、`auto/*`）也会加徽标，文案用 Magpie 自己的 `routing group`。这样 Magpie 分配给 agent 的路由组（例如 `group/never-stuck` = 永不卡住）在 Hermes 菜单里不会因为没有标注而像是消失了。

## 它怎么工作

插件是一个 Hermes 统一插件包，包含两半：

- `dashboard/plugin_api.py`：在 Hermes 后端读取本机 Magpie 的 `/v1/models`，拿不到时回退到 `~/.config/magpie/providers.json`。
- `desktop/plugin.js`：通过 Hermes Desktop 插件 SDK 的 `MODEL_MENU_ROW_AREA`，按模型 id 给菜单行加供应商徽标。

数据每 15 秒刷新一次，所以你在 Magpie 里新增供应商、调整模型，不需要改这个仓库的代码。它不修改 Hermes 核心代码，不写 `config.yaml`，也不碰会话数据。

## 安装

要求：

- Hermes Desktop（带原生桌面插件 SDK）
- 本机正在运行 Magpie 网关，默认 `http://127.0.0.1:3425`
- Magpie 配置在默认位置 `~/.config/magpie/providers.json`

命令行安装：

```bash
hermes plugins install tom-hanks/hermes-magpie-provider --enable
```

这是自定义 Git 源，Hermes 会提示“未审核来源”，属于正常现象。

也可以使用一键安装链接：

```text
hermes://plugin/install?repo=tom-hanks/hermes-magpie-provider&enable=1
```

安装后在 Hermes Desktop 里打开 **Capabilities → Plugins**：

1. 确认 **Magpie Provider** 已启用。
2. 如果列表里没有桌面半部，点 **Rescan**，或按 `⌘K` → **Reload desktop plugins**。
3. 打开模型菜单，具体模型行应该出现供应商徽标。

如果桌面半部单独显示为关闭状态，手动打开它即可。统一插件包的代理半部和桌面半部是两个开关。

## 验证

```bash
hermes plugins list | grep magpie
```

菜单中预期效果：

| 模型 | 徽标 |
| --- | --- |
| `workbuddy/deepseek-v4.1-flash` | `WorkBuddy` |
| `dumate/deepseek-v4-pro` | `百度搭子 DuMate` |
| `intern-inkstone/deepseek-v4.1-flash-1017` | `书生·端砚` |
| `modelscope/deepseek-ai/DeepSeek-V4-Flash-0731` | `魔塔` |
| `group/never-stuck` | `routing group` |
| `auto/kimi-k3.1-pro` | `routing group` |

供应商名称来自 Magpie 自己的 `magpie_label`，所以显示文案和 Magpie 界面一致。

注意：徽标只说明「这一行是什么」。Hermes 当前实际使用哪个模型由 Hermes 自己保存的选择决定，插件不能替它切换；如果 Magpie 给 hermes 分配的是 `group/never-stuck`，而 Hermes 顶部的模型胶囊显示某个具体模型，那需要在模型菜单里选中 `永不卡住`（Never Stuck）或让 Magpie 重新 apply。

## 更新

```bash
hermes plugins update magpie-provider
```

如果 Hermes Desktop 没有自动刷新，去 **Capabilities → Plugins** 点 **Rescan**，或重启应用。

## 卸载

```bash
hermes plugins disable magpie-provider
hermes plugins remove magpie-provider
```

## 限制

- 只能装饰模型菜单里已经存在的行，不能凭空增加模型。Magpie 新增了模型 id 而 Hermes 模型列表没刷新时，先让 Hermes 重新发现模型，或手动更新 `config.yaml` 里的模型列表。
- 徽标依赖 Hermes 后端半部。只启用桌面半部时，插件不会报错，但不会显示徽标。
- Magpie 网关不可达时回退到 `~/.config/magpie/providers.json`；这里有些供应商 `name` 为空，此时显示供应商标识本身（例如 `workbuddy`），仍然可以区分。
- 本地配置目录不是默认位置时，可以设置 `MAGPIE_CONFIG_DIR`；网关地址不是默认值时，可以设置 `MAGPIE_GATEWAY_URL`。

## 开发

桌面半部是未编译的 ESM，不需要构建。开发时把仓库软链到 Hermes 插件目录：

```bash
git clone https://github.com/tom-hanks/hermes-magpie-provider ~/src/hermes-magpie-provider
ln -s ~/src/hermes-magpie-provider ~/.hermes/plugins/magpie-provider
hermes plugins enable magpie-provider
```

软链安装会被标记为 `linked`，保存 `desktop/plugin.js` 后 Hermes Desktop 会自动同步并热重载。

检查插件：

```bash
hermes plugins doctor magpie-provider
hermes plugins show magpie-provider
```

## 安全

- 只读本机 Magpie 的模型目录，不发送任何数据到外部服务。
- 不包含密钥、令牌或账号信息。
- 不修改 Hermes 核心代码、Hermes 配置或 Magpie 配置。

## License

MIT
