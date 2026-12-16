# ContractDiff 提交清单（DeveloperWeek 2027 Hackathon）

项目速览：ContractDiff 是 OpenAPI 契约变更审查台，代码在独立仓库 `https://github.com/Lightofwang/hackathon-devpost-developerweek-2027` 根目录，本地运行 `pip install -r requirements.txt && uvicorn main:app --port 8000`。比赛线上 2027-01-25 至 02-11，截止 2027-02-11 10:00 PT（约 2027-02-12 02:00 CST）。奖金总池 $11,000+，多个 sponsor challenge 各 $1,000 现金。

## 1. 演示视频要求
- 是否必需、时长上限、上传平台：待确认（完整 instructions 未公布，报名后复核）
- 建议先按 <3 分钟 YouTube 公开视频准备：开场一句话 → 载入示例 v1/v2 → 运行对比看风险徽章与 breaking 列表 → 迁移清单 → Mock 复制 → 结尾

## 2. 公开部署要求
- 是否必需 live URL：待确认；建议部署公开 demo 增加竞争力
- 推荐：Render/Railway 免费层从独立仓库根目录部署，启动命令 `uvicorn main:app --host 0.0.0.0 --port $PORT`
- 约束：不用 Vercel（短信验证收不到），不用自有 VPS 直部署（暴露 IP）

## 3. 平台表单填写
- 双预注册：Devpost + Eventbrite 都要完成
- 赛道：自选 sponsor challenge（优先 DevTools 相关）或自由选题，报名时按 sponsor 列表确认
- Tagline（英文）：Catch breaking API changes before your clients do.
- 代码链接：https://github.com/Lightofwang/hackathon-devpost-developerweek-2027
- 资格复核：报名时再读 rules 全文，确认中国不在例外地区、无 KYC 领奖要求

## 4. 评审权重与提交前检查
- Round 1：Progress / Concept / Feasibility；Round 2：各 sponsor 自行评审
- 检查：双预注册完成、仓库公开且 MIT 可识别、demo 可访问、视频公开、表单字段完整、截止前提交
