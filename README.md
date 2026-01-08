# ZDM Crawler - 什么值得买优惠信息聚合系统

<div align="center">

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-green)
![MySQL](https://img.shields.io/badge/MySQL-5.7%2B-orange)
![License](https://img.shields.io/badge/License-MIT-yellow)

一个基于 Python/FastAPI 的什么值得买（SMZDM）优惠信息爬取、监控和 AI 分析系统

[功能特性](#功能特性) • [快速开始](#快速开始) • [使用指南](#使用指南) • [API 文档](api-文档) • [部署指南](#部署指南)

</div>

---

## 目录

- [功能特性](#功能特性)
- [技术架构](#技术架构)
- [项目结构](#项目结构)
- [快速开始](#快速开始)
- [配置说明](#配置说明)
- [使用指南](#使用指南)
- [API 文档](#api-文档)
- [高级功能](#高级功能)
- [部署指南](#部署指南)
- [常见问题](#常见问题)
- [更新日志](#更新日志)
- [贡献指南](#贡献指南)
- [许可证](#许可证)

---

## 功能特性

### 🕷️ 爬虫系统

#### 全站爬取
- **智能发现**：自动爬取 SMZDM 发现页的 24 小时/3 天热门优惠
- **增量更新**：基于数据库智能去重，只保存新商品
- **过期验证**：使用 Selenium 验证优惠是否已过期
- **多源聚合**：整合多个数据源，确保信息全面

#### 定向搜索（Playwright 驱动）
- **关键词搜索**：根据关键词精确搜索特定商品
- **15 层反检测**：完整的浏览器指纹伪装
  - navigator.webdriver 隐藏
  - WebGL、Canvas 指纹伪造
  - 插件、设备信息伪装
  - 真实的鼠标轨迹模拟
- **智能重试**：自动处理连接失败、验证码等问题
- **Cookie 管理**：支持导入浏览器 Cookie，保持登录状态

### 🎯 监控系统

#### 智能监控
- **AI 语义匹配**：
  - 自动分词理解用户意图（"vivo手机" → 品牌"vivo" + 类型"手机"）
  - 排除配件、周边等干扰项
  - 支持同义词和变体识别
- **价格过滤**：设置最高价格阈值
- **用户偏好**：自定义偏好用于 AI 分析（如"大内存"、"国产品牌"）

#### SKU 聚合
- **智能聚合**：自动将同款商品的不同来源链接聚合为一组
- **最低价追踪**：自动找出聚合组中的最低价
- **链接统计**：显示有多少个商家在售
- **去重机制**：避免重复提醒同一商品

### 🤖 AI 分析

#### 商品评估
- **推荐指数**：0-10 分评分，是否值得购买
- **评论分析**：抓取并分析真实用户评论
- **优缺点总结**：自动提取商品的优缺点
- **购买建议**：结合用户偏好给出个性化建议

#### AI 匹配逻辑
```
搜索："vivo手机"
✓ 匹配：vivo X300 智能手机、vivo Pad5 Pro
✗ 排除：vivo 蓝牙耳机（配件）、vivo 手机壳（周边）
```

### 🎨 Web 界面

#### 商品管理
- **卡片式展示**：直观的商品卡片，图片、价格、商城一目了然
- **多维筛选**：按分类、价格区间、时间筛选
- **智能排序**：按价格、时间、热度排序
- **快速搜索**：实时搜索商品标题

#### 监控管理
- **一键添加**：关键词、价格、偏好一键配置
- **状态切换**：快速启用/禁用监控
- **搜索日志**：详细的搜索过程记录，包括 AI 匹配判断
- **实时提醒**：监控命中后立即通知

#### Cookie 配置
- **可视化界面**：无需手动编辑配置文件
- **状态检测**：实时显示 Cookie 是否有效
- **一键测试**：测试连接是否正常
- **导入导出**：支持 EditThisCookie 格式

### 📊 搜索日志系统

- **详细记录**：记录每次搜索的完整过程
- **AI 判断追踪**：查看每个商品的 AI 匹配判断结果
- **错误诊断**：清晰的错误信息和解决建议
- **统计信息**：找到商品数、创建告警数一目了然

---

## 技术架构

### 技术栈

| 层次 | 技术 | 说明 |
|------|------|------|
| **后端框架** | FastAPI | 高性能异步 Python Web 框架 |
| **数据库** | MySQL 5.7+ + SQLAlchemy ORM | 关系型数据库 + ORM |
| **爬虫引擎** | Playwright (Chromium) | 现代化的浏览器自动化 |
| **AI 分析** | OpenAI API / 智谱 AI | 大语言模型接口 |
| **前端** | 原生 HTML/CSS/JavaScript | 无框架依赖，轻量级 |
| **定时任务** | 内置 Scheduler | 基于 threading 的后台任务 |
| **配置管理** | Pydantic Settings | 类型安全的配置管理 |

### 核心设计

#### 分层架构
```
┌─────────────┐
│   Web UI    │  HTML/CSS/JS
└──────┬──────┘
       │
┌──────▼──────┐
│  API Layer  │  FastAPI Routes
└──────┬──────┘
       │
┌──────▼──────┐
│Business Logic│  Services + CRUD
└──────┬──────┘
       │
┌──────▼──────┐
│   Data Layer│  SQLAlchemy ORM
└──────┬──────┘
       │
┌──────▼──────┐
│  Database   │  MySQL
└─────────────┘
```

#### 单例模式
- `CookieManager`：全局 Cookie 管理
- `AIAnalyzer`：AI 分析器复用
- `AutoRefresher`：定时任务调度器

#### 并发控制
- 基于 `threading.Lock()` 的浏览器并发控制
- 爬虫状态互斥，避免重复运行
- 数据库连接池管理

---

## 项目结构

```
zdm-crawler/
├── app/
│   ├── api/routes/              # API 路由层
│   │   ├── products.py          # 商品接口
│   │   ├── monitor.py           # 监控接口（含日志接口）
│   │   └── cookies_config.py    # Cookie 配置接口
│   ├── crawler/                 # 爬虫模块
│   │   ├── spider.py            # 全站爬虫（Requests）
│   │   ├── targeted_spider.py   # 定向搜索爬虫（Playwright）
│   │   ├── scheduler.py         # 定时任务调度
│   │   ├── validator.py         # 过期验证（Selenium）
│   │   ├── cookie_manager.py    # Cookie 管理
│   │   ├── cookie_loader.py     # Cookie 加载器
│   │   ├── categories.py        # 商品分类检测
│   │   └── user_agents.py       # UA 池
│   ├── crud/                    # 数据库操作层
│   │   ├── product.py           # 商品 CRUD
│   │   ├── monitor.py           # 监控 CRUD（含 AI 匹配）
│   │   └── search_log.py        # 搜索日志 CRUD
│   ├── models/                  # SQLAlchemy 数据模型
│   │   ├── product.py           # 商品模型
│   │   └── monitor.py           # 监控模型（含 AlertGroup、SearchLog）
│   ├── schemas/                 # Pydantic 验证模型
│   │   └── product.py           # 商品 Schema
│   ├── services/                # 业务服务层
│   │   └── ai_analyzer.py       # AI 分析服务（单例）
│   ├── database/                # 数据库连接
│   │   └── connection.py        # Session 管理
│   ├── config.py                # 配置管理（Pydantic Settings）
│   └── main.py                  # 应用入口
├── static/                      # 静态资源
│   ├── css/
│   │   └── style.css            # 样式文件
│   └── js/
│       ├── main.js              # 主逻辑
│       └── settings.js          # 设置页逻辑
├── templates/                   # HTML 模板
│   └── index.html               # 单页应用
├── requirements.txt             # Python 依赖
├── .env.example                 # 环境变量示例
├── start.bat                    # Windows 启动脚本
├── create_search_logs_table.py  # 搜索日志表创建脚本
└── README.md                    # 项目文档
```

---

## 快速开始

### 环境要求

- **Python**: 3.10 或更高版本
- **MySQL**: 5.7 或更高版本
- **Chrome**: 最新版本（Playwright 自动下载）
- **操作系统**: Windows / Linux / macOS
- **内存**: 建议 2GB 以上
- **磁盘**: 建议 5GB 以上可用空间

### 安装步骤

#### 1. 克隆项目

```bash
git clone https://github.com/yourusername/zdm-crawler.git
cd zdm-crawler
```

#### 2. 创建虚拟环境（推荐）

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/macOS
python3 -m venv venv
source venv/bin/activate
```

#### 3. 安装依赖

```bash
pip install -r requirements.txt
```

#### 4. 安装 Playwright 浏览器

```bash
python -m playwright install chromium
```

#### 5. 配置环境变量

```bash
# 复制配置文件模板
cp .env.example .env

# 编辑配置文件
# Windows: notepad .env
# Linux/macOS: nano .env
```

#### 6. 创建数据库

```sql
CREATE DATABASE smzdm DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

#### 7. 启动应用

```bash
# 方式一：直接运行（推荐）
python app/main.py

# 方式二：使用 uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 9527 --reload

# 方式三：Windows 双击启动
start.bat
```

#### 8. 访问应用

打开浏览器访问：http://localhost:9527

---

## 配置说明

### 环境变量配置

编辑 `.env` 文件：

```env
# ==================== 数据库配置 ====================
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=smzdm

# ==================== AI 配置（可选）====================
# OpenAI 官方 API
OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxx
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o-mini

# 或使用智谱 AI（推荐，性价比高）
# OPENAI_API_KEY=your_zhipu_api_key
# OPENAI_BASE_URL=https://open.bigmodel.cn/api/paas/v4
# OPENAI_MODEL=glm-4-flash

# ==================== 爬虫配置 ====================
# 全站爬取配置
CRAWLER_MAX_PAGES=5           # 每次爬取最大页数
CRAWLER_INTERVAL_MINUTES=10   # 爬取间隔（分钟）

# 定向搜索配置
TARGETED_MAX_PAGES=3          # 搜索最大页数
TARGETED_INTERVAL_MINUTES=30  # 搜索间隔（分钟）
MONITOR_SEARCH_INTERVAL=3     # 监控搜索间隔（全站爬取次数）

# 过期验证配置
VALIDATE_EXPIRED=true         # 是否验证过期
VALIDATE_TIMEOUT_SECONDS=10   # 验证超时时间

# ==================== 服务器配置 ====================
SERVER_HOST=0.0.0.0
SERVER_PORT=9527
```

### Cookie 配置（可选但推荐）

#### Web 界面配置

1. 安装 Chrome 扩展：[EditThisCookie](https://chrome.google.com/webstore/detail/editthiscookie)
2. 访问 [什么值得买](https://www.smzdm.com) 并登录
3. 点击扩展图标，选择 "Export" → "JSON 格式"
4. 复制导出的 JSON
5. 在本应用的"设置"页面粘贴并保存

#### 手动配置

编辑 `data/cookies.json`（需先创建目录）：

```json
[
  {
    "name": "session_id",
    "value": "your_session_id",
    "domain": ".smzdm.com",
    "path": "/",
    "sameSite": "Lax"
  }
]
```

---

## 使用指南

### 基础使用

#### 1. 浏览商品

- 访问首页即可看到最新爬取的商品
- 使用顶部的筛选器按分类、价格筛选
- 点击商品卡片查看详情或跳转到 SMZDM

#### 2. 添加监控

1. 点击"定向监控"标签
2. 输入监控关键词：
   - **简单关键词**：`手机`、`显卡`、`iPhone`
   - **品牌+品类**：`vivo手机`、`小米笔记本`（AI 会自动分词）
3. 可选设置：
   - **最高价格**：只在低于此价格时提醒
   - **偏好**：如"大内存优先、国行、不要曲面屏"
4. 点击"添加监控"

#### 3. 查看命中提醒

- 点击"定向监控" → "命中提醒"标签
- 每个聚合组显示：
  - SKU 名称（AI 提取的标准名称）
  - 最低价和来源商城
  - 链接数量
  - AI 分析结果（如果配置了）
- 点击展开可查看所有相关链接

#### 4. 查看搜索日志

- 在监控列表中，点击某个监控的"日志"按钮
- 查看该关键词的搜索过程：
  - 搜索了几页
  - 找到多少商品
  - 每个商品的 AI 匹配判断
  - 创建了多少告警
  - 详细的错误信息（如果有）

### 高级使用

#### 手动触发搜索

**方式一：Web 界面**
- 在监控页面点击"立即搜索"按钮
- 或在商品页面使用搜索框搜索

**方式二：API 调用**
```bash
curl -X POST "http://localhost:9527/api/crawler/search?keyword=iPhone"
```

#### 配置定时任务

系统默认定时任务：
- **每 10 分钟**：全站爬取 + 清理 24 小时前的旧数据
- **每 30 分钟**：对所有启用的监控执行定向搜索

修改定时任务间隔需编辑 `app/crawler/scheduler.py`

#### 导出数据

使用 API 导出：
```bash
# 导出所有商品
curl "http://localhost:9527/api/products?limit=1000" > products.json

# 只导出特定分类
curl "http://localhost:9527/api/products?category=数码&limit=1000" > digital_products.json
```

---

## API 文档

### 商品接口

#### 获取商品列表

```http
GET /api/products
```

**查询参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| page | int | 否 | 页码，默认 1 |
| page_size | int | 否 | 每页数量，默认 20 |
| category | string | 否 | 分类筛选 |
| keyword | string | 否 | 关键词搜索 |
| min_price | float | 否 | 最低价格 |
| max_price | float | 否 | 最高价格 |
| sort_by | string | 否 | 排序字段：article_time/price/voted |
| sort_order | string | 否 | 排序方向：asc/desc |

**响应示例：**
```json
{
  "items": [
    {
      "id": 12345,
      "title": "iPhone 15 Pro Max 256GB",
      "price": "¥8999",
      "price_value": 8999.0,
      "url": "https://...",
      "pic_url": "https://...",
      "mall": "京东",
      "category": "数码",
      "voted": 95,
      "article_time": "2024-01-07 12:00:00"
    }
  ],
  "total": 150,
  "page": 1,
  "page_size": 20
}
```

#### 手动触发爬取

```http
POST /api/crawler/start
```

**查询参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| max_pages | int | 否 | 最大爬取页数，默认 5 |

**响应示例：**
```json
{
  "success": true,
  "message": "爬取完成，新增 50 条商品",
  "new_count": 50
}
```

#### 定向搜索

```http
POST /api/crawler/search
```

**查询参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| keyword | string | 是 | 搜索关键词 |
| max_pages | int | 否 | 最大页数，默认 3 |

### 监控接口

#### 添加监控

```http
POST /api/monitor/add
```

**查询参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| keyword | string | 是 | 监控关键词 |
| max_price | float | 否 | 最高价格 |
| preferences | string | 否 | 用户偏好 |

#### 获取监控列表

```http
GET /api/monitor/list
```

#### 获取命中提醒

```http
GET /api/monitor/alerts
```

**查询参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| unread_only | bool | 否 | 是否只看未读，默认 false |
| grouped | bool | 否 | 是否聚合显示，默认 true |

#### 获取搜索日志

```http
GET /api/monitor/search-logs
```

**查询参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| monitor_id | int | 否 | 监控 ID，不传则返回所有 |
| limit | int | 否 | 返回数量，默认 50 |

#### 获取日志详情

```http
GET /api/monitor/search-logs/{log_id}
```

**响应示例：**
```json
{
  "id": 1,
  "keyword": "vivo手机",
  "status": "success",
  "products_found": 40,
  "alerts_created": 3,
  "start_time": "2024-01-07 16:00:00",
  "end_time": "2024-01-07 16:05:00",
  "log_content": "[16:00:00] 开始定向搜索: vivo手机...\n[16:00:10] 第 1 页获取到 20 条结果..."
}
```

---

## 高级功能

### AI 匹配原理

系统使用 AI 进行语义理解，而非简单的字符串匹配：

**示例 1：品牌+品类**
```
监控：vivo手机
✓ 匹配：vivo X300 智能手机、vivo Pad5 Pro
✗ 排除：vivo 蓝牙耳机（品类不匹配）
✗ 排除：华为手机（品牌不匹配）
```

**示例 2：智能过滤**
```
监控：小米笔记本
✓ 匹配：小米 Air 13、小米 Pro 15
✗ 排除：小米笔记本包（配件）
✗ 排除：小米显示器（品类不同）
```

### SKU 聚合算法

同款商品在不同渠道、不同促销下会被聚合成一组：

**聚合前：**
```
1. iPhone 15 Pro Max 256GB - 京东 ¥8999
2. Apple iPhone15PM 256G - 天猫 ¥8899
3. iPhone 15 Pro Max 256G 黑色 - 拼多多 ¥8799
```

**聚合后：**
```
SKU：iPhone 15 Pro Max 256GB
最低价：¥8799（拼多多）
链接数：3 个
AI 分析：7/10，价格不错，建议入手
```

### 搜索日志详情

日志包含以下信息：

**成功案例：**
```
[16:00:00] 开始定向搜索: vivo手机，数据库已有 1234 条记录
[16:00:05] 正在搜索第 1/2 页...
[16:00:08] 第 1 页获取到 20 条结果
[16:00:15] 第 2 页获取到 20 条结果
[16:00:18] 开始保存 15 条新商品到数据库...
[16:00:20] 保存完成，新增 15 条商品，共 40 条结果待匹配
[16:00:21] 开始检查监控匹配...
[16:00:22] 🔍 检查监控 [vivo手机] vs 商品 [vivo X300 智能手机...]
[16:00:23]   → 调用AI智能匹配...
[16:00:25]   ✓ AI判断: YES - [vivo手机] 匹配 [vivo X300...]
[16:00:25]   ✅ 匹配成功: [vivo手机] ← vivo X300...
[16:00:30] 处理监控 [vivo手机] 的 3 个匹配商品...
[16:00:32] 处理聚合组 [vivo X300]，包含 3 个商品
[16:00:35] 最低价: ¥3999 (京东)
[16:00:36] 开始 AI 分析 (收集到 8 条评论)...
[16:00:40] AI 分析完成: 推荐指数 7/10，性价比不错...
[16:00:41] ✅ 聚合组 [vivo X300] 已创建，包含 3 个链接
[16:00:42] 📊 本次定向搜索共 3 条监控命中
[16:00:43] 匹配完成，创建 3 条告警
```

**错误案例：**
```
[16:05:00] 开始定向搜索: iPhone...
[16:05:10] ❌ 搜索失败: 浏览器连接错误
提示：这可能是由于访问过于频繁触发反爬限制，系统会自动重试。
```

### Cookie 管理

**为什么要配置 Cookie？**

- 避免触发验证码
- 可以爬取登录后才能看到的内容
- 提高爬取成功率

**Cookie 有效期：**
- 通常 7-30 天
- 过期后需重新配置

**更新 Cookie：**
1. 访问"设置"页面
2. 查看 Cookie 状态
3. 点击"测试连接"验证
4. 如过期，重新导入并保存

---

## 部署指南

### Docker 部署（推荐）

#### 1. 创建 Dockerfile

```dockerfile
FROM python:3.10-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    default-libmysqlclient-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 安装 Playwright
RUN python -m playwright install chromium
RUN python -m playwright install-deps chromium

# 复制应用代码
COPY . .

# 暴露端口
EXPOSE 9527

# 启动命令
CMD ["python", "app/main.py"]
```

#### 2. 创建 docker-compose.yml

```yaml
version: '3.8'

services:
  mysql:
    image: mysql:5.7
    environment:
      MYSQL_ROOT_PASSWORD: your_password
      MYSQL_DATABASE: smzdm
      MYSQL_CHARACTER_SET_SERVER: utf8mb4
      MYSQL_COLLATION_SERVER: utf8mb4_unicode_ci
    volumes:
      - mysql_data:/var/lib/mysql
    ports:
      - "3306:3306"

  app:
    build: .
    ports:
      - "9527:9527"
    environment:
      DB_HOST: mysql
      DB_PORT: 3306
      DB_USER: root
      DB_PASSWORD: your_password
      DB_NAME: smzdm
    depends_on:
      - mysql
    restart: unless-stopped

volumes:
  mysql_data:
```

#### 3. 启动服务

```bash
docker-compose up -d
```

### 服务器部署

#### 使用 Supervisor（Linux）

1. 安装 Supervisor：
```bash
sudo apt-get install supervisor
```

2. 创建配置文件 `/etc/supervisor/conf.d/zdm-crawler.conf`：
```ini
[program:zdm-crawler]
directory=/path/to/zdm-crawler
command=/path/to/venv/bin/python app/main.py
user=www-data
autostart=true
autorestart=true
stderr_logfile=/var/log/zdm-crawler.err.log
stdout_logfile=/var/log/zdm-crawler.out.log
```

3. 启动服务：
```bash
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start zdm-crawler
```

#### 使用 Nginx 反向代理

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:9527;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

---

## 常见问题

### Q1: 爬虫运行但没抓到商品？

**可能原因：**
1. IP 被临时限制
2. 触发验证码
3. 网络连接问题

**解决方案：**
- 查看搜索日志：点击监控的"日志"按钮
- 增加 Cookie：配置登录后的 Cookie
- 降低频率：修改定时任务间隔
- 检查网络：确保能访问 SMZDM

### Q2: AI 匹配不准确？

**可能原因：**
1. AI 模型选择不当
2. 关键词表达不清晰

**解决方案：**
- 使用具体的关键词：`vivo手机` 比 `手机` 更准确
- 添加偏好说明：如"不要耳机、不要配件"
- 更换 AI 模型：使用 `gpt-4o-mini` 或 `glm-4-flash`

### Q3: 评论抓取失败？

**可能原因：**
1. 详情页需要登录
2. 触发反爬验证
3. 页面结构变化

**解决方案：**
- 配置 Cookie：导入登录后的 Cookie
- 评论抓取是可选功能，不影响主要功能
- 查看日志了解具体错误

### Q4: 数据库连接失败？

**检查清单：**
```bash
# 1. MySQL 是否运行
sudo systemctl status mysql

# 2. 数据库是否存在
mysql -u root -p
> SHOW DATABASES;

# 3. 用户权限是否正确
> GRANT ALL PRIVILEGES ON smzdm.* TO 'root'@'localhost';
> FLUSH PRIVILEGES;
```

### Q5: Playwright 浏览器启动失败？

**解决方案：**
```bash
# 重新安装浏览器
python -m playwright install chromium --with-deps

# 检查系统依赖
# Ubuntu/Debian
sudo apt-get install libnss3 libnspr4 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 libxkbcommon0 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libgbm1 libasound2

# CentOS/RHEL
sudo yum install nss libX11 libXcomposite libXcursor libXdamage libXext libXi libXtst cups-libs libXScrnSaver GConf2 alsa-lib atk cups-lib libXrandr libXScrnSaver pango libxkbcommon xorg-x11-fonts-100dpi xorg-x11-fonts-75dpi xorg-x11-fonts-cyrillic xorg-x11-fonts-misc xorg-x11-fonts-Type1
```

### Q6: 定时任务不执行？

**检查步骤：**
1. 查看日志：确认 AutoRefresher 是否启动
2. 检查监控：确保监控已启用
3. 手动触发：测试爬虫是否正常工作

### Q7: 内存占用过高？

**优化方案：**
1. 减少并发：不要同时运行多个搜索
2. 清理旧数据：定期清理超过 24 小时的数据
3. 调整数据库连接池大小

---

## 更新日志

### v1.3.0 (2024-01-07)

**新增功能：**
- ✨ 搜索日志系统：详细记录每次搜索的过程
- ✨ AI 匹配判断日志：查看每个商品的匹配过程
- ✨ 浏览器健康检查：自动检测并重启失效的浏览器
- ✨ 连接错误智能识别：自动重试机制优化
- ✨ 错误诊断增强：前端日志显示友好的错误提示

**优化改进：**
- 🎨 监控列表新增"日志"按钮
- 🎨 日志弹出框显示完整的搜索过程
- 🎨 AI 匹配失败时记录详细原因
- 🔨 改进异常处理，增加重试成功率

### v1.2.0 (2024-01-06)

**新增功能：**
- ✨ AI 语义匹配：智能分词理解用户意图
- ✨ SKU 智能聚合：自动合并同款商品
- ✨ Cookie 配置界面：可视化 Cookie 管理
- ✨ 评论分析：抓取并分析用户评论

**优化改进：**
- 🎨 Web 界面重构，更现代的 UI 设计
- 🔨 爬虫性能优化，减少被封概率
- 📝 完善文档和注释

### v1.1.0 (2024-01-05)

**新增功能：**
- ✨ 定向搜索功能（基于 Playwright）
- ✨ 15 层反检测机制
- ✨ 监控命中提醒
- ✨ 商品分类自动检测

**优化改进：**
- 🔨 从 Selenium 迁移到 Playwright
- 📝 添加 API 文档

### v1.0.0 (2024-01-04)

**初始版本：**
- 🎉 全站爬取功能
- 🎉 监控系统
- 🎉 Web 界面
- 🎉 定时任务

---

## 贡献指南

欢迎贡献代码！请遵循以下规范：

### 开发规范

1. **代码风格**：遵循 PEP 8
2. **提交信息**：使用清晰的 commit message
3. **测试**：确保功能正常后再提交

### 提交 PR

1. Fork 项目
2. 创建特性分支：`git checkout -b feature/AmazingFeature`
3. 提交更改：`git commit -m 'Add some AmazingFeature'`
4. 推送分支：`git push origin feature/AmazingFeature`
5. 提交 Pull Request

### 报告 Bug

请在 Issues 中提供：
- 问题描述
- 复现步骤
- 错误日志
- 环境信息（OS、Python 版本等）

---

## 许可证

本项目采用 [MIT License](LICENSE) 开源协议。

```
MIT License

Copyright (c) 2024 ZDM Crawler

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

---

## 致谢

- [什么值得买](https://www.smzdm.com) - 优惠信息来源
- [FastAPI](https://fastapi.tiangolo.com/) - 现代化的 Python Web 框架
- [Playwright](https://playwright.dev/) - 强大的浏览器自动化工具
- [OpenAI](https://openai.com/) / [智谱 AI](https://bigmodel.cn/) - AI 分析能力支持

---

## 联系方式

- Issues：[GitHub Issues](https://github.com/yourusername/zdm-crawler/issues)
- Email：your-email@example.com

---

<div align="center">

**如果这个项目对你有帮助，请给个 ⭐ Star 支持一下！**

Made with ❤️ by [Your Name]

</div>
