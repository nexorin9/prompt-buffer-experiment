# Docker 部署指南

## 环境要求

- Docker 20.10+
- Docker Compose 2.0+

## 快速开始

### 1. 克隆或复制项目

确保项目已复制到目标服务器。

### 2. 配置环境变量

复制 `.env.example` 并填写实际的 API 密钥：

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```env
OPENAI_API_KEY=your_openai_api_key_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here
```

### 3. 构建并启动服务

```bash
# 构建 Docker 镜像
docker-compose build

# 启动服务
docker-compose up -d
```

### 4. 验证服务

访问 `http://localhost:8000` 查看 API 文档。

检查服务状态：

```bash
docker-compose ps
docker-compose logs -f
```

## 运行测试

```bash
# 运行 pytest
docker-compose run prompt-buffer-test
```

## 停止服务

```bash
# 停止服务（保留数据）
docker-compose down

# 停止并删除数据卷（谨慎使用）
docker-compose down -v
```

## 日志查看

```bash
# 查看所有服务日志
docker-compose logs -f

# 查看特定服务日志
docker-compose logs -f prompt-buffer
```

## 常见问题

### 1. 端口已被占用

修改 `docker-compose.yml` 中的端口映射：

```yaml
ports:
  - "8080:8000"  # 将主机 8080 映射到容器 8000
```

### 2. API 密钥配置

确保 `.env` 文件中的 API 密钥正确，否则服务无法访问 LLM。

### 3. 权限问题

如果遇到文件权限问题，检查目录权限：

```bash
# 确保数据目录存在
mkdir -p data results experiments
```

## 高级配置

### 自定义构建参数

```bash
# 使用特定 Python 版本
docker-compose build --build-arg PYTHON_VERSION=3.11-slim
```

### 增加内存限制

在 `docker-compose.yml` 中添加：

```yaml
deploy:
  resources:
    limits:
      memory: 4G
```

## Kubernetes 部署

如需部署到 Kubernetes，请参考 `k8s/` 目录（如有）或创建相应的 Deployment 和 Service 配置。

## 备份与恢复

### 备份数据

```bash
# 备份 results 和 experiments 目录
docker run --rm -v $(pwd):/app -v /backup/path:/backup alpine \
  sh -c "cd /app && tar czf /backup/prompt-buffer.tar.gz results experiments"
```

### 恢复数据

```bash
docker run --rm -v $(pwd):/app -v /backup/path:/backup alpine \
  sh -c "cd /app && tar xzf /backup/prompt-buffer.tar.gz"
```

## 更新服务

```bash
# 拉取最新代码
git pull

# 重新构建镜像
docker-compose build

# 重启服务
docker-compose up -d
```

## 监控

### 健康检查

服务内置健康检查，可通过以下命令查看：

```bash
docker ps  # 查看 health status
```

### Prometheus 指标

如需集成 Prometheus，可添加 metrics 端点（需要额外配置）。

## 许可证

本项目采用 MIT 许可证。详见 LICENSE 文件。