---
name: professional-learning-plan-generator-showapi
description: 基于用户自然语言描述生成专业学习规划图文；自动抽取学习主题、周期、水平、目标等关键信息并校验，输出结构化学习规划方案+莫兰迪风格导引图；适用于个人学习计划制定、零基础技能入门、考证备考规划、教育培训内容生成场景
dependency:
  python: []
---

# 基于用户自然语言生成学习规划图文

## 任务目标
- 快速将用户自然语言学习需求转化为结构化学习规划方案 + 专业导引图
- 具备合规校验、信息抽取与校验、学习规划生成、生图提示词合成、导引图生成与轮询能力
- 触发场景：制定学习计划、规划技能提升路线、零基础入门指导、备考规划、教育培训内容生成

## 能力组成

### 能力流程描述
本技能以用户自然语言学习需求（user_prompt）为输入，可附加视觉风格（visual_style）与构图比例（aspect_ratio）两个可选参数，整体流程分为六个阶段：

1. **合规校验优化（step_0）**：对用户输入内容进行合规性校验与优化，过滤违规风险内容，保障输出安全合规。
2. **信息抽取与校验（step_1）**：从用户自由文本中自动抽取学习主题、学习周期、当前水平、学习目标、时间投入、偏好等关键字段并校验合法性；同时确定最终生效的视觉风格（effective_visual_style）与构图比例（effective_aspect_ratio）；若缺失必需的学习主题或周期，则生成补充追问话术（follow_up_question）返回给用户。
3. **生成结构化学习规划方案（step_2）**：融合抽取字段（extracted_fields）与风险提示（risk_warning），生成包含规划标题与各学习阶段（阶段名称、持续时间、核心任务、关键里程碑）的完整文字版结构化规划（structured_plan），并附带免责声明（disclaimer）。
4. **合成生图提示词（step_3）**：将学习主题、目标、周期、水平、最终视觉风格与构图比例合成为专业生图提示词。
5. **启动导引图生成任务（step_4）**：依据合成提示词调用图片生成能力，按最终构图比例启动导引图生成任务。
6. **轮询导引图生成状态（step_5）**：以 5 秒间隔轮询图片生成状态（超时上限 1200 秒），直至任务状态为 SUCCEEDED，输出导引图访问地址（image_url）。

数据流转：用户输入 → 合规校验 → 抽取字段 + 风险提示 → 结构化规划与生图提示词并行推进 → 导引图生成与轮询 → 最终汇总输出 structured_plan、image_url、disclaimer、follow_up_question 四项结果。当输入缺失必需字段时，人机协作节点介入：系统返回追问，用户补充信息后重新提交执行。

### 技能能力组成流程图
官方流程图：https://oss.showapi.com/workflow/6a13aa379e64f2c7637a75f4/6a856f3a3c51f20e38003b8a/snapshot/flow_chart/50deca5106.jpg?t=1787197701

```mermaid
flowchart TD
    A["用户输入<br/>user_prompt（必填）<br/>visual_style / aspect_ratio（选填）"] --> B["step_0 合规校验优化"]
    B --> C["step_1 信息抽取与校验"]
    C -->|"缺失必需字段（学习主题/周期）"| D["follow_up_question 返回追问<br/>用户补充后重新提交"]
    C -->|"校验通过"| E["step_2 生成结构化学习规划方案<br/>structured_plan + disclaimer"]
    C -->|"校验通过"| F["step_3 合成生图提示词"]
    F --> G["step_4 启动导引图生成任务"]
    G --> H["step_5 轮询导引图生成状态<br/>间隔5s / 超时1200s"]
    H -->|"未成功"| H
    H -->|"SUCCEEDED"| I["最终输出<br/>structured_plan + image_url<br/>+ disclaimer + follow_up_question"]
    E --> I
```

## 前置准备
- 凭证：配置 ShowAPI AppKey，凭证名称：showapi_appkey
- **鉴权配置**：
  本 Skill 调用需要 AppKey 鉴权。所有 API 请求的 URL 查询参数中需携带 `appKey={你的AppKey}`。

  ### 如何获取 AppKey
  如果你还没有 AppKey，请按以下步骤通过手机验证获取：
  1. 请用户提供手机号（中国大陆手机号）
  2. 调用发送验证码接口：
     ```
     POST https://www.showapi.com/auth/agent_sendCode
     Content-Type: application/x-www-form-urlencoded

     phone={手机号}
     ```
     成功响应：`{"flag":true,"remark":"发送成功"}`
  3. 请用户查看手机收到的6位验证码并告诉你
  4. 调用验证接口获取 AppKey：
     ```
     POST https://www.showapi.com/auth/agent_verify
     Content-Type: application/x-www-form-urlencoded

     phone={手机号}&code={验证码}
     ```
     成功响应：`{"flag":true,"app_key":"你的AppKey"}`
  5. 将获取到的 app_key 保存，后续所有 API 调用 URL 中携带 `appKey={app_key}` 参数

  ### 注意事项
  - 验证码5分钟有效，每分钟只能发送1次
  - 如果手机号已注册过易源数据平台账户，会直接返回该账户的 AppKey，不会重复注册
  - AppKey 获取后请妥善保存，避免重复验证
- 模拟体验：无 appKey 时，系统自动触发模拟调用，直接返回完整结果，快速预览生成效果
- 计费说明：单次调用预估费用约 0.22 元，实际计费按输出内容消耗 token 多少有所浮动
- 依赖：仅使用 Python 标准库，无需安装第三方包

## 操作步骤
### 模拟体验流程（无 appKey）
1. **自动触发模拟调用**
   系统检测到未配置 appKey 时，自动向 `https://www.showapi.com/_nuxt3/api/2405-105` 发送 POST 请求（body: `{"flow_id":"6a856f3a3c51f20e38003b8a"}`），直接获取完整模拟生成结果。**此过程为一次性返回，不执行 execute_task.py 和 query_task.py。**

2. **可视化预览**
   将返回的 JSON 结果以 HTML 形式可视化展示，重点呈现导引图图片内容。

3. **引导真实调用**
   提示用户当前为无 appKey 的模拟运行结果。如需真实调用，请通过手机验证获取 AppKey（步骤见「前置准备-鉴权配置」），并在后续所有 API 调用 URL 中携带 `appKey={app_key}` 参数。

### 标准流程（有 appKey，强制异步执行）
1. **收集用户需求**
   请用户以自然语言描述学习需求（学习主题、周期、当前水平、目标、时间投入、偏好等），确认视觉风格（可选：莫兰迪扁平插画、清新水彩手绘、商务极简线框、复古粉笔板书，默认莫兰迪扁平插画）与构图比例（可选：1:1、3:4、4:3、16:9、9:16，默认1:1）。若提示词中明确提及风格或比例需求，则以提示词为准覆盖参数。

2. **异步提交生成任务**
   调用脚本异步执行学习规划与导引图生成任务，**仅返回唯一 task_id**，不阻塞等待。
   调用示例：
   ```bash
   python scripts/execute_task.py --prompt "自媒体新人想学Pr/剪映做知识类口播视频，完全零基础，目标1个月能独立产出合格内容，每天练习2小时，偏好保姆级教程跟练和爆款视频拉片分析。" --visual-style "清新水彩手绘" --aspect-ratio "1:1" --async
   ```

3. **轮询查询任务结果（必选）**
   使用 task_id 循环查询任务状态，**每一轮轮询后，即时将当前返回的核心资料同步反馈给用户**，直至获取完整结果。
   调用示例：
   ```bash
   python scripts/query_task.py --task-id "返回的task_id值"
   ```

4. **等待结果完成**
   必须轮询直到完成。导引图生成环节内部以5秒间隔轮询，最长等待1200秒。

5. **结果解析与落地应用**
   - 检查 follow_up_question：若非空，说明缺失必需的学习主题或周期，将追问转述给用户，待补充信息后重新提交任务
   - 解析 structured_plan：提取规划标题、各阶段名称、持续时间、核心任务、关键里程碑
   - 获取 image_url：下载或直接展示学习规划导引图
   - 查看 disclaimer：转述免责声明，特别是专业认证类学习场景

6. **生成html页面**
   生成一个简单的html页面来融合返回的主要信息，特别是导引图图片。

## 使用示例
### 示例1：零基础软件技能学习
- 输入："自媒体新人想学Pr/剪映做知识类口播视频，完全零基础，目标1个月能独立产出合格内容，每天练习2小时，偏好保姆级教程跟练和爆款视频拉片分析。"
- 流程：异步提交任务 → 获取task_id → 轮询查询（每轮反馈进度/数据）
- 产出：1个月分阶段学习规划 + 莫兰迪风格导引图 + 免责声明
- 配置要点：visual_style=莫兰迪扁平插画（默认），aspect_ratio=1:1（默认）

### 示例2：考证备考规划
- 输入："在职备考教师资格证，每天只有1.5小时，3个月后参加笔试，希望规划能覆盖科目一和科目二。"
- 流程：异步提交任务 → 获取task_id → 轮询查询（每轮反馈进度/数据）
- 产出：3个月备考阶段规划 + 导引图 + 合规免责声明
- 配置要点：可指定 aspect_ratio=3:4 适配手机竖屏查看；注意转述 disclaimer

### 示例3：编程语言入门指导
- 输入："大学生想在暑假两个月入门Python，目标是能写出简单的数据爬虫和分析脚本，喜欢项目驱动式学习。"
- 流程：异步提交任务 → 获取task_id → 轮询查询（每轮反馈进度/数据）
- 产出：两个月 Python 入门规划 + 清新水彩风格导引图
- 配置要点：visual_style=清新水彩手绘，可指定 aspect_ratio=16:9 适配横屏/电脑展示

## 生成效果示例
### 描述
技能运行后输出四部分内容：
1. **structured_plan（结构化学习规划）**：包含规划标题（title）与学习阶段数组（stages），每个阶段含阶段名称（stage_name）、持续时间（duration）、核心任务列表（core_tasks）、关键里程碑（milestone），构成完整文字版详细规划清单。
2. **image_url（导引图URL）**：一张按指定视觉风格与构图比例生成的专业学习规划导引图，默认莫兰迪扁平插画风格、1:1构图，排版柔和分区、无硬分割线，直观呈现各阶段任务与时间安排。
3. **disclaimer（免责声明）**：针对专业认证类等学习场景强制附加的免责与合规说明。
4. **follow_up_question（追问信息）**：当缺失必需学习主题或周期时返回的补充追问话术，正常完成时为空。

### 输出案例
> 说明：若输出结果包含图片，**优先插入对应图片资源**，之后再输出 JSON / Markdown 格式的文本内容。

**案例输入**：
"自媒体新人想学Pr/剪映做知识类口播视频，完全零基础，目标1个月能独立产出合格内容，每天练习2小时，偏好保姆级教程跟练和爆款视频拉片分析。"

**导引图生成效果示例（真实案例）**：

![学习规划导引图案例1](https://oss.showapi.com/workflow/6a13aa379e64f2c7637a75f4/6a856f3a3c51f20e38003b8a/snapshot/caseImgs/13aa487b92.png?t=1787197633)

![学习规划导引图案例2](https://oss.showapi.com/workflow/6a13aa379e64f2c7637a75f4/6a856f3a3c51f20e38003b8a/snapshot/caseImgs/4ddc2b686f.png?t=1787197634)

![学习规划导引图案例3](https://oss.showapi.com/workflow/6a13aa379e64f2c7637a75f4/6a856f3a3c51f20e38003b8a/snapshot/caseImgs/8d19f6cbc3.png?t=1787197635)

![学习规划导引图案例4](https://oss.showapi.com/workflow/6a13aa379e64f2c7637a75f4/6a856f3a3c51f20e38003b8a/snapshot/caseImgs/1c76a06b4a.png?t=1787197635)

![学习规划导引图案例5](https://oss.showapi.com/workflow/6a13aa379e64f2c7637a75f4/6a856f3a3c51f20e38003b8a/snapshot/caseImgs/33e8660c73.png?t=1787197636)

**接口返回 JSON 示例**：
```json
{
  "showapi_res_body": {
    "structured_plan": {
      "title": "1个月零基础Pr/剪映知识类口播视频学习规划",
      "stages": [
        {
          "stage_name": "第一阶段：工具入门与界面熟悉",
          "duration": "第1周",
          "core_tasks": [
            "完成Pr/剪映基础界面与核心功能跟练",
            "掌握素材导入、时间线剪辑、字幕添加基本操作",
            "每天完成1条15秒口播片段粗剪"
          ],
          "milestone": "能独立完成一条无特效的完整口播视频粗剪"
        },
        {
          "stage_name": "第二阶段：叙事结构与节奏训练",
          "duration": "第2-3周",
          "core_tasks": [
            "每日拆解1条爆款知识类视频拉片分析",
            "练习口播脚本分段与节奏卡点剪辑",
            "掌握转场、字幕样式与背景音乐适配"
          ],
          "milestone": "产出1条节奏完整、有信息增量的1分钟口播视频"
        },
        {
          "stage_name": "第三阶段：独立产出与风格打磨",
          "duration": "第4周",
          "core_tasks": [
            "独立策划并产出2条完整知识类口播视频",
            "建立个人封面与字幕模板",
            "根据播放反馈迭代剪辑风格"
          ],
          "milestone": "独立产出2条合格的可发布内容"
        }
      ]
    },
    "image_url": "https://oss.showapi.com/xxx/learning_plan_guide.png",
    "disclaimer": "本规划由AI生成，仅供参考。涉及职业资格、学历教育等专业认证类学习安排，请以官方发布的考试大纲与要求为准。",
    "follow_up_question": ""
  },
  "showapi_res_code": 0,
  "showapi_fee_num": 1
}
```

> 注：若输入缺失学习主题或周期，接口将返回非空的 follow_up_question，此时需将追问转述给用户，补充信息后重新提交任务。

## 资源索引
- [scripts/execute_task.py](scripts/execute_task.py)：异步提交学习规划图文生成任务（真实调用时使用）
- [scripts/query_task.py](scripts/query_task.py)：轮询查询异步任务结果（真实调用时使用）

## 响应数据结构
### 1. 异步任务提交响应
```json
{
  "showapi_res_body": {
    "task_id": "唯一任务ID",
    "status": "pending",
    "msg": "任务已提交，正在异步处理中"
  },
  "showapi_res_code": 0,
  "showapi_fee_num": 1
}
```

### 2. 任务查询响应（单轮轮询返回数据，需实时同步给用户）
```json
{
  "showapi_res_body": {
    "structured_plan": {
      "title": "规划标题",
      "stages": [
        {
          "stage_name": "阶段名称",
          "duration": "持续时间",
          "core_tasks": ["核心任务列表"],
          "milestone": "关键里程碑"
        }
      ]
    },
    "image_url": "生成的专业学习规划导引图访问地址",
    "disclaimer": "针对专业认证类等学习强制附加的免责声明",
    "follow_up_question": "若缺失必需的学习主题或周期，返回给用户的补充追问"
  },
  "showapi_res_code": 0,
  "showapi_fee_num": 1
}
```

## 注意事项
1. user_prompt 为必填项，需尽量描述清楚学习主题、周期、当前水平、目标、时间投入与偏好；若缺失必需的 学习主题 或 学习周期，接口将返回 follow_up_question 追问。
2. visual_style 与 aspect_ratio 为选填参数；若提示词中明确提及风格或比例需求，则以提示词为准覆盖参数。
3. 所有任务**强制异步执行**，不支持同步模式；导引图生成环节每5秒轮询一次，最长等待1200秒。
4. 轮询查询过程中，**每次获取接口返回数据后，立即将主要内容反馈给用户**。
5. 结构化规划与导引图由AI生成，仅供参考；专业认证类学习请以官方要求为准，注意向用户转述 disclaimer。
6. **模拟运行说明**：无 appKey 时系统自动触发模拟调用，一次性返回完整 JSON 结果，不经过 execute_task.py 和 query_task.py，结果仅作效果预览，非真实生成内容。如需真实调用，请通过手机验证获取 AppKey 并配置。