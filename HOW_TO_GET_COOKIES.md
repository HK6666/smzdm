# 如何获取什么值得买 Cookies

## 方法 1：使用 EditThisCookie 扩展（推荐）⭐

### 步骤：

1. **安装扩展**
   - Chrome: [EditThisCookie](https://chrome.google.com/webstore/detail/editthiscookie/fngmhnnpilhplaeedifhccceomclgfbg)
   - Edge: [EditThisCookie](https://microsoftedge.microsoft.com/addons/detail/editthiscookie/fngmhnnpilhplaeedifhccceomclgfbg)

2. **登录什么值得买**
   - 访问 https://www.smzdm.com
   - 完成登录

3. **导出 Cookies**
   - 点击浏览器右上角的 EditThisCookie 图标（饼干图标）
   - 点击 "Export" 按钮
   - 选择 "JSON" 格式下载

4. **保存文件**
   - 将下载的文件重命名为 `smzdm_cookies.json`
   - 放在项目根目录：`C:\Users\11421\Desktop\zdm-crawler\smzdm_cookies.json`

## 方法 2：手动复制（备用方案）

### 步骤：

1. **登录什么值得买**
   - 访问 https://www.smzdm.com
   - 完成登录

2. **打开开发者工具**
   - 按 F12
   - 切换到 "Application" 标签页

3. **找到 Cookies**
   - 左侧菜单 > Cookies > https://www.smzdm.com

4. **复制所有 Cookies**
   - 手动复制每个 cookie 的 name、value 等信息
   - 按照以下格式组装：

```json
[
  {
    "name": "cookie_name_1",
    "value": "cookie_value_1",
    "domain": ".smzdm.com",
    "path": "/",
    "expires": 1735689600,
    "httpOnly": true,
    "secure": true,
    "sameSite": "Lax"
  },
  {
    "name": "cookie_name_2",
    "value": "cookie_value_2",
    "domain": ".smzdm.com",
    "path": "/",
    "expires": 1735689600,
    "httpOnly": true,
    "secure": true,
    "sameSite": "Lax"
  }
]
```

5. **保存文件**
   - 保存为 `smzdm_cookies.json`
   - 放在项目根目录

## 验证 Cookies

运行测试脚本验证：

```bash
python test_single_comment.py
```

如果看到 "成功获取评论"，说明 cookies 有效！

## 重要提示

1. **Cookies 会过期** - 通常 7-30 天有效
2. **保密** - 不要分享 `smzdm_cookies.json` 文件
3. **定期更新** - 如果遇到验证码，重新导出 cookies
4. **添加到 .gitignore** - 防止提交到代码仓库

```bash
# 在 .gitignore 中添加
smzdm_cookies.json
```

## 故障排除

**问题：仍然遇到验证码**
- 解决：重新导出 cookies（旧的已过期）

**问题：加载 cookies 失败**
- 解决：检查 JSON 格式是否正确

**问题：文件找不到**
- 解决：确认文件在项目根目录，文件名是 `smzdm_cookies.json`
