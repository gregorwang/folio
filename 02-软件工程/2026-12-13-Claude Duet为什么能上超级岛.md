---
标题: Claude Duet 为什么能上小米超级岛，以及怎么在自己的 APP 里做到
方向: 软件工程
主题: 安卓开发
概念:
  - "[[实时更新]]"
  - "[[超级岛]]"
  - "[[焦点通知]]"
  - "[[状态栏胶囊]]"
  - "[[通知渠道]]"
  - "[[自定义通知视图]]"
  - "[[前台服务]]"
  - "[[厂商定制系统]]"
  - "[[优雅降级]]"
来源: 仓库主人的提问：「为什么 Claude Duet 这个软件能够使用小米的超级岛？……最后这份文档得教会我该怎么做成 Claude Duet 这个样子」
日期: 2026-12-13
已读: false
---

# Claude Duet 为什么能上小米超级岛，以及怎么在自己的 APP 里做到

> [!summary] 一句话
> 小米确实有一条要授权的「上岛」路（焦点通知 / 超级岛服务，要认证、预审、白名单、线上验证），但 Claude Duet 最可能走的不是这条，而是**安卓 16 自带的公共通道「实时更新」（Live Updates）**：APP 只要按谷歌定的规矩发一条「正在进行中」的标准通知，并举手申请「把我提升到显眼位置」，澎湃 OS 3 就会自己把它画成超级岛。不用跟小米签任何东西，三星等厂商也接这条路。之所以丝滑，是因为**岛是系统画的，APP 只交数据**；你以前做砸，大概率是让 AI 自己去画（自定义布局、悬浮窗）或者走了小米私有协议却没有权限。

```mermaid
mindmap
  root((上超级岛))
    你看到的
      黑色胶囊 图标加一行字
      点开是普通通知
      任务完成后是对话通知
    小米私有路 焦点通知
      要认证 预审 白名单
      miui.focus.param 字段
      大岛小岛模板
      只管小米
    安卓公共路 实时更新
      安卓16 谷歌统一
      九个条件
      状态栏胶囊
      厂商自己决定怎么画
    小米怎么接
      澎湃OS3基于安卓16
      把提升通知画成岛
      开发者拆ChatGPT通知的证据
      三星立即栏同理
    你为什么做砸
      自己画 自定义视图
      悬浮窗假岛
      私有字段没权限
      条件少一个就不提升
      进程被杀 更新太频繁
    动手做
      选合规场景
      渠道 权限 通知本体
      ProgressStyle 进度
      胶囊短文字 系统倒计时
      更新与结束
      老版本降级
      AI任务 按状态设计
    测试与交付
      小米14 开发者选项
      dumpsys 验证
      检查清单
      给AI的提示词
```

## 一、你截图里看到的到底是什么

### 第一张截图：状态栏中间那颗黑色胶囊

先把现象说清楚。你的第一张截图里，屏幕最上方、时间和电量中间，有一颗黑色的胶囊：左边是 Claude Duet 的图标（那个橙色圆底上的两个圈），右边是一行白字「新闻读法与 JLPT 读解」，字太长被截断了。胶囊下面是你正在用的另一个 APP 的界面，跟 Claude Duet 完全无关。也就是说：**你根本没打开 Claude Duet，它却在系统最显眼的位置告诉你「我这边有一件事正在进行」。**

这颗胶囊就是小米澎湃 OS 3 的「超级岛」。它的意思是：你之前让 Claude 去做「新闻读法与 JLPT 读解」这份文档，Claude 在云端干活，手机上的 Claude Duet 把「这件事正在进行」挂在了岛上。

几个值得注意的细节：

- 胶囊里只有**一个图标 + 一行字**，没有进度条，没有按钮，没有花哨动画。
- 它的样式（黑底、圆角、字体、截断方式）和小米自家应用上岛时**完全一致**，看不出是第三方做的。
- 它出现在别的 APP 上方，说明它不是 Claude Duet 自己画在屏幕上的东西，而是系统状态栏的一部分。

这三点后面会变成关键证据。

### 第二张截图：任务做完之后的那条通知

第二张截图是锁屏上的通知卡片：标题写着「Claude Duet · 2分钟」「日语学习」，下面是一个带头像的「Claude」说了一大段话（告诉你新闻读法和 JLPT 读解两篇文档写好了），最底下有个「回复」。

这一条**不是**岛，而是任务结束后发的普通通知。从长相看，它是安卓标准的「对话式通知」（官方叫 MessagingStyle：有发消息的人、有头像、有消息正文）加一个「直接回复」按钮（官方叫 RemoteInput，就是你不用打开 APP，在通知上直接打字回复）。

这两张图放在一起，正好是一个完整的生命周期：

1. 任务开始 → 发一条「正在进行」的通知 → 系统把它提升成岛。
2. 任务进行中 → 不断更新这条通知（标题、进度）。
3. 任务结束 → 撤掉「正在进行」的通知（岛消失）→ 发一条普通的对话通知告诉你结果。

> [!tip] 先记住这个生命周期
> 你以后自己做，也就是这三步：**开始时挂上、进行中更新、结束时撤掉并换成普通通知**。所有复杂度都藏在「挂上」那一步要满足的条件里。

### 「灵动岛」这类东西是怎么来的

为了理解为什么这件事在安卓上一直很乱，需要一点历史背景。

- **2022 年，苹果在 iPhone 14 Pro 上推出「灵动岛」**，配套给开发者的接口叫「实时活动」（Live Activities）。苹果一家做硬件、做系统、定规矩，所以所有 APP 用同一套接口，效果统一。
- **安卓这边是很多家厂商各自为政。** 小米做了「焦点通知」和后来的「超级岛」，三星做了「实时通知」（Live Notifications）和「立即栏」（Now Bar），OPPO 有「流体云」，vivo 有「原子岛」，荣耀、华为也各有一套。每家都是自己定接口、自己审核谁能用。对第三方开发者来说，这就是一场噩梦：想让自己的 APP 在所有手机上都「上岛」，就得一家一家去申请、一家一家去适配。
- **2025 年的安卓 16，谷歌终于出手统一**，推出了「实时更新」（Live Updates）：一套写在安卓系统本身里的公共规矩。APP 按这个规矩发通知，系统就会把它提升到状态栏、锁屏、通知栏顶部这些显眼位置。各家厂商再把这条公共通道接到自己的岛、自己的立即栏上。

你的记忆停留在第二阶段（「要找小米授权」），而 Claude Duet 用的是第三阶段的东西。这就是你困惑的根源。

## 二、你没记错：小米确实有一条要授权的路

先肯定你的记忆是对的。小米官方确实有一套需要申请的上岛机制，而且门槛不低。把它讲清楚，后面你才能看明白「另一条路」省掉了什么。

### 直觉：包下商场的大屏广告位

想象一个商场。商场中庭有一块最显眼的大屏。你想让自己店铺的信息上这块屏，有两种办法：

1. **找商场管理处包下广告位。** 你要提交营业执照、提交你打算放的内容和效果图、管理处审核、试播、再正式放。好处是你可以定制画面，坏处是每个商场都得这么谈一遍。
2. **用商场的公共广播系统。** 商场有一套全国统一的「寻人寻物 / 紧急通知」格式，任何店铺只要按格式填好表格（几个固定的栏目），广播员就会用商场自己的声音、自己的版式播出去。你不能定制画面，但不用谈判，而且这套格式在所有商场都通用。

小米的「焦点通知 / 超级岛服务」就是第一种：包广告位。安卓 16 的「实时更新」就是第二种：公共广播。

### 专业说法：焦点通知与小米超级岛服务

小米官方文档把这套私有机制叫做**焦点通知**，原文定义是「集通知、活动等重要信息于一体」的通知形式，跟随澎湃 OS 推出。到了澎湃 OS 3，在焦点通知的基础上加了「岛」的形态，开发者文档里叫**小米超级岛服务**。官方文档有两句关键信息：

- 焦点通知「需要开发者发起申请邮件至 mipush-permission@xiaomi.com」，申请要附上应用信息、通知场景说明、产品方案截图和使用声明，长期使用的权限「统一申请至当年 12 月 31 日」，到期要重新申请。
- 设备侧版本差异很大：澎湃 OS 1「需要单独适配……当前阶段不建议接入了」；OS 2 可以用焦点通知模板；OS 3 才有岛。

### 走小米私有路要过几道关

根据小米澎湃 OS 开发者平台的「接入流程」页面，完整流程大致是：

| 步骤 | 要做什么 | 门槛 |
| --- | --- | --- |
| 1. 注册开发者 | 注册小米账号并完成开发者认证 | 人工审核，1–3 个工作日 |
| 2. 创建应用 | 创建应用、完善资料、上传安装包 | 审核 1–3 个工作日；国内和海外平台互相独立 |
| 3. 开通推送（可选） | 想用云端推送来创建和更新岛，就先开通小米推送 | 只在手机本地操作可跳过 |
| 4. 开通超级岛服务 | 在应用详情里启用「小米超级岛」，填联系信息，配置签名指纹 | 需要配置证书指纹 |
| 5. 场景预审 | 用文字描述你要在什么场景上岛 | 含运营活动、促销、借款等内容可能被驳回 |
| 6. 正式方案审核 | 提交从通知开始到结束的所有变化节点、每个节点显示什么、效果图 | 再审一次 |
| 7. 白名单联调 | 把自己的测试手机加入「设备白名单」 | 白名单 30 天有效，每个应用最多 10 台 |
| 8. 线上验证 | 提交正式安装包和验证方法，申请线上验证 | 「未经审核的场景上线，会导致应用的小米超级岛服务停用」 |
| 9. 灰度放量 | 通过后逐步放开 | 大约 7–15 天才全量；每新增一个场景，重新走 5–8 |

另外，第三方研究整理（ElectricWave 项目的调研文档，引用了小米官方页面）还提到场景限制：服务要有明确的开始和结束、总时长不超过 12 小时，不能用于营销推广、拉活跃，要么是用户自己发起的任务，要么是需要反复查看的高关注信息，要么是错过会有严重后果的信息。长期常驻的服务、纯公告、普通社交消息都不适合。

> [!warning] 一个个人开发者走这条路有多难
> 光是第 1 步「开发者认证」就可能把你挡在门外（研究文档里写的是企业开发者认证）。即使过了，还要为每一个场景单独过预审和正式审核，测试手机还只能加 10 台、每 30 天续一次。这条路是给美团、滴滴、麦当劳这种有专人对接的大公司准备的。

### 技术上长什么样

小米私有路在代码层面是「在一条普通安卓通知上，额外塞一包小米才认识的数据」。按小米开发指南：

- 先用反射读系统属性 `persist.sys.feature.island`，判断手机支不支持岛；再读系统设置里的 `notification_focus_protocol`，值是 1、2 或 3，分别对应 OS 1、2、3 的协议版本。
- 通过一个小米专有的内容提供者地址 `content://miui.statusbar.notification.public`，调用 `canShowFocus`，问系统「我这个 APP 现在有没有焦点通知权限」。
- 把一大段 JSON 字符串放进通知的附加数据（extras）里，键名叫 `miui.focus.param`，外层是 `param_v2`，里面有 `bigIslandArea`（大岛：A 区、B 区分别放什么图文）、`smallIslandArea`（小岛）、`baseInfo`、`ticker`、`timeout`、`islandTimeout` 等字段；图片要另外放进 `miui.focus.pics`，按钮放进 `miui.focus.actions`。
- 具体字段以小米单独发布的《小米超级岛模板库》PDF 为准。

最关键的一点：**如果你没有权限，这包数据会被系统忽略。** 开发指南里有个参数 `filterWhenNoPermission`：设为 false 时，没权限的通知按普通通知显示；设为 true 时，直接被过滤掉。也就是说，你哪怕把 JSON 写得一字不差，只要小米后台没给你开权限，岛就不会出现。

这很可能就是你以前「疯狂 push AI」的结局之一：AI 在网上搜到了 `miui.focus.param`，照猫画虎写了一大段 JSON，结果在你手机上只显示成一条普通通知，或者干脆什么都不显示。

### 为什么「不可能每个厂商都做授权」

你的直觉完全正确：Anthropic 这样一家公司，不可能为了一个功能去跟小米、三星、OPPO、vivo、荣耀、华为……一家一家签协议、过审核、维护各家不同的 JSON 模板。就算做了，下一次小米更新模板库，代码又得跟着改（GitHub 上有开发者在自己项目的议题里就写过「模板库更新后要同步改」这种提醒）。

所以合理的推断是：Claude Duet 没走这条路。那它走的是哪条？

## 三、真正的答案：安卓 16 的「实时更新」

### 直觉：系统给「正在进行的事」开了一条公共通道

回到商场的比喻。安卓 16 相当于在所有商场统一安装了一套公共广播系统，规则写在安卓系统源代码里，谁都能查到：

- 你要广播的必须是「正在发生、有开始有结束、用户自己发起、需要时刻关注」的事（比如「您叫的车还有 3 分钟到」），不能是广告。
- 你要按固定的表格填（标题、正文、进度条、一句很短的关键信息），不能自己设计版面。
- 你要事先在 APP 的「营业执照」（安装清单）上写明「我会用这个广播」。
- 你每次广播都要举手说「请把我放到显眼位置」。

只要这几条都满足，系统就会把你的通知「提升」（promote）：放到通知栏最顶上、默认展开、锁屏上显示、状态栏上出现一颗小胶囊。至于这颗胶囊在小米手机上长什么样、在三星手机上长什么样，**是各家厂商自己画的**，APP 管不着，也不用管。

### 专业说法：实时更新 / 被提升的常驻通知

谷歌官方把这个功能叫 **Live Updates**（中文可译作「实时更新」），技术上它是一种**被提升的常驻通知**（promoted ongoing notification）。官方文档的描述是：实时更新把重要的进展汇总给用户，让用户不打开 APP 就能跟踪进度；系统会提升这类通知，但用户可以临时把它划掉，或者把它降级回普通通知。被提升的通知有两个外观特点：**默认展开、不能折叠**。

它出现在三个地方：

1. **通知栏顶部**（排在所有普通通知前面）
2. **锁屏**
3. **状态栏胶囊**（官方叫 status bar chip，就是你截图里那颗东西在原生安卓上的样子）

### 九个条件：少一个都不会被提升

这是整篇文档最重要的一张表。官方文档原话是「你的通知必须满足以下**全部**条件才能成为实时更新」。我把每一条翻译成大白话：

| # | 官方条件 | 大白话 | 常见踩坑 |
| --- | --- | --- | --- |
| 1 | 样式必须是标准样式、`BigTextStyle`、`CallStyle`、`ProgressStyle` 或 `MetricStyle` 之一 | 只能用系统提供的几种「表格」：普通通知、长文字、通话、进度、指标（`MetricStyle` 是更新的版本才有的） | 用了 `MessagingStyle`（聊天样式）、`InboxStyle` 等就不行 |
| 2 | 必须在安装清单里声明 `android.permission.POST_PROMOTED_NOTIFICATIONS` | 在 APP 的「营业执照」上写明要用这个功能；这是「普通权限」，不会弹窗问用户 | 忘了写，AI 也经常不知道有这个权限 |
| 3 | 必须用 `EXTRA_REQUEST_PROMOTED_ONGOING` 或 `NotificationCompat.Builder#setRequestPromotedOngoing` 请求提升 | 每条通知都要举手说「请提升我」 | 只写了权限、没举手 |
| 4 | 必须是 ongoing（常驻，设置 `FLAG_ONGOING_EVENT`） | 这条通知必须是「正在进行中」，用户不能随手划掉 | 普通通知发出去就没了 |
| 5 | 必须设置标题（`contentTitle`） | 必须有标题 | 只写了正文 |
| 6 | **不能**设置自定义内容视图（`customContentView`，即 `RemoteViews`） | **不能自己设计版面** | 这是让 AI「做一个灵动岛」时最常见的错误 |
| 7 | **不能**是分组摘要（`setGroupSummary`） | 不能是那种「你有 5 条新消息」的汇总通知 | 用了通知分组的 APP 容易踩 |
| 8 | **不能** `setColorized(true)` | 不能给整条通知染上背景色 | 想做得好看反而被取消资格 |
| 9 | 通知渠道的重要程度**不能**是 `IMPORTANCE_MIN` | 发这条通知的「频道」不能被设为最低优先级 | 为了不打扰用户把渠道设得太低 |

官方文档还有一句容易被忽略的话：「**厂商可以强制执行额外的资格条件，请查阅它们的文档。**」也就是说，小米、三星可以在这九条之外再加条件。小米有没有加、加了什么，我没查到公开说明（这一点放在后面「我不能确认的地方」）。

> [!warning] 第 6 条是「丝滑」的真正来源
> 你可能会觉得「不能自定义版面」是个限制。恰恰相反，它是丝滑的原因：版面全由系统画，动画、圆角、截断、深浅色切换、和别的岛的排队逻辑全是系统的，APP 只交几个字段。**APP 没有机会把它画丑。** 你之前做不丝滑，很可能就是因为你（或 AI）在亲手画这颗岛。

### 用来检查和设置的几个接口

安卓 16 还提供了几个辅助接口，用来在代码里确认「到底有没有被提升」：

| 接口 | 作用 | 注意 |
| --- | --- | --- |
| `Notification.hasPromotableCharacteristics()` | 检查这条通知**在结构上**是否满足条件 | 它**不**检查用户有没有在设置里关掉你的实时更新 |
| `NotificationManager.canPostPromotedNotifications()` | 检查你的 APP 有没有声明权限、**并且**用户有没有允许 | AndroidX 里对应 `NotificationManagerCompat.canPostPromotedNotifications()`，要 `androidx.core` 1.17.0 或更高 |
| `Notification.FLAG_PROMOTED_ONGOING` | 系统发出去之后，这个标记表示「系统真的提升了它」 | 用来事后验证 |
| `Settings.ACTION_APP_NOTIFICATION_PROMOTION_SETTINGS` | 打开系统设置里「允许这个 APP 显示实时更新」的页面 | 有些手机没有这个页面，要防止崩溃 |

还有一个版本细节：安卓 API 的差异表显示，`setShortCriticalText`、`hasPromotableCharacteristics`、`FLAG_PROMOTED_ONGOING` 是在 API 36（安卓 16）加入的，而平台自带的 `Notification.Builder.setRequestPromotedOngoing` 是在 API 36.1（安卓 16 的季度更新版）才加入的。好在 AndroidX 的 `NotificationCompat.Builder.setRequestPromotedOngoing()` 在 `androidx.core` 1.17.0 就有了，它会帮你在不同版本上用正确的方式举手。**所以推荐一律用 AndroidX 的写法**，不要直接用平台的 `Notification.Builder`。

### 状态栏胶囊里显示什么

官方文档对原生安卓的胶囊有一组很具体的规则，理解它们有助于你设计「岛上那一行字」：

- 用 `setShortCriticalText`（一段很短的关键文字）或 `setWhen`（一个时间点）来告诉胶囊显示什么。
- 胶囊最大宽度是 **96dp**（大约一根手指宽多一点）。
- 文字少于 7 个字符：整段显示。
- 能显示的部分不到一半：只显示图标。
- 能显示一半以上：尽量多显示。
- 如果 `when` 时间在未来 2 分钟以上，胶囊会**自动倒计时**，比如现在 10:05、`when` 是 10:10，胶囊显示「5min」。
- 用 `setUsesChronometer` 加 `setChronometerCountDown` 可以让胶囊显示一个**由系统走表的计时器**，APP 不需要每秒更新。
- 进度不确定时，胶囊只显示小图标。

> [!example] 小米的岛和原生胶囊不完全一样
> 你截图里的岛显示的是「新闻读法与 JLPT 读解」这么长一串字，明显超过 96dp 能放下的长度，所以澎湃 OS 并不是照搬原生胶囊的规则，而是用了自己的岛样式（更宽，文字可能取自通知标题或短文字）。具体取哪个字段，小米没有公开文档，我只能说「样式由小米决定」。这也正好说明：**同一条标准通知，在不同厂商手机上长得不一样，是正常的，也是你不用管的。**

### 官方说什么能用、什么不能用

官方对「什么事情配上实时更新」有三个关键词：**正在进行、用户发起、时效性强**。

| 合适 | 不合适 |
| --- | --- |
| 正在导航 | 广告、促销 |
| 正在通话 | 聊天消息（这就是为什么任务完成的那条对话通知不上岛） |
| 正在打车、等车 | 普通提醒 |
| 正在送外卖 | 还没开始的日历事件 |
| 正在进行的锻炼 | 「快捷入口」（官方让你用桌面小组件或快捷设置磁贴） |
| 正在关注的比赛（要提供「取消固定」按钮） | 快递物流跟踪（官方原话：用户不需要时刻盯着） |

还有几条行为规范：

- 用户划掉了，**不要重新发**；用 `setDeleteIntent` 知道用户划掉了。
- 进度暂时算不出来时，不要显示空白，用「思考中…」「重新规划路线…」这类正在进行的占位文字。官方原文就举了「Thinking...」这个例子，这和 AI 助手的场景出奇地吻合。
- 不要让第三方（比如别人给你发的消息）触发实时更新。

用这套标准看 Claude Duet：**你让 Claude 做一份文档（用户发起），Claude 正在云端干活（正在进行，有明确的开始和结束），你想知道它什么时候做完（需要关注）**。完全符合。而任务完成后的「Claude 说：……写好了」是一条消息，不属于实时更新，所以它用了普通的对话通知。这个分工非常标准。

## 四、小米是怎么接住这条公共通道的

### 先确认你的手机满足前提

实时更新是安卓 16 才有的东西。所以第一个前提是：你的小米 14 现在跑的是**基于安卓 16 的澎湃 OS 3**。你截图里能看到超级岛，而超级岛本身就是澎湃 OS 3 的功能，所以这一点基本可以确定。你也可以自己核对：设置 → 我的设备 → 全部参数，看「Android 版本」那一栏是不是 16。

### 直觉：小米把「公共广播」接到了自己的大屏上

回到商场比喻。安卓 16 的公共广播系统装好之后，每个商场（厂商）要决定：广播的内容显示在哪？

- 谷歌自己的 Pixel：显示在状态栏左上角一颗小胶囊里。
- 三星：显示在锁屏底部的「立即栏」（Now Bar）和状态栏。
- 小米：显示在超级岛里。

也就是说，**小米不需要给 Claude Duet 授权，因为 Claude Duet 根本没有在跟小米说话，它在跟安卓说话**。安卓说「这条通知符合提升条件」，小米的系统界面（状态栏、锁屏）接到这个结论之后，用自己的岛样式把它画出来。这就像你用标准的 USB-C 线给手机充电，不需要手机厂商为你这根线单独认证。

这时候小米自己那条「焦点通知」私有路就变成了**增强选项**：如果你想要更丰富的岛（大岛里左右分区、放图片、放按钮、自定义超时时间），可以去申请；如果你只要「图标 + 一行字 + 点开看详情」，公共通道就够了。

### 证据一：你自己的截图

你的截图本身就是一条证据，虽然不是决定性的：

- 岛里只有**图标 + 一行文字**，没有图片、没有分区、没有按钮。这正好是「标准通知字段能提供的全部东西」：小图标、标题或短文字。走小米私有路的 APP 往往会利用大岛的 A 区、B 区放更多信息（比如外卖 APP 的骑手头像和预计时间），Claude Duet 没有这么做。
- 它在任务进行期间一直挂着，任务完成后换成了一条普通的对话通知。这和实时更新「正在进行时提升、结束后撤掉」的生命周期一致。

光凭外观不能百分之百排除「它申请了小米权限但只用了最简单的模板」这种可能，所以需要第二条证据。

### 证据二：有开发者把 ChatGPT 的通知拆开看过

GitHub 上有一个开发者在某个开源项目的议题里（标题就叫「关于小米灵动岛：可以用 Android 16 原生 Live Updates 实现」，2026 年 10 月），用安卓的调试命令 `adb shell dumpsys notification --noredact`，把 ChatGPT 安卓版（包名 `com.openai.chatgpt`）在小米手机上**上了岛的**那条通知完整地打印了出来。打印结果里有这些东西：

| 字段 | 值 | 说明 |
| --- | --- | --- |
| 通知渠道 | `codex_remote_session` | ChatGPT 的「远程任务」渠道，场景和 Claude Duet 的后台任务几乎一样 |
| 标记 | 包含 `PROMOTED_ONGOING` | 系统确实提升了它 |
| 附加数据 | `android.requestPromotedOngoing=true` | APP 举手申请了提升 |
| 附加数据 | `android.shortCriticalText` | 胶囊里的短文字 |
| 样式 | `BigTextStyle` | 九个条件里允许的样式之一：标题是会话名，正文是当前步骤，外加一个按钮 |
| 其他标记 | `ONGOING_EVENT`、`NO_CLEAR`、`FOREGROUND_SERVICE`、`ONLY_ALERT_ONCE`、`SILENT` | 常驻、不能清除、由前台服务挂着、只提醒一次、静音 |
| 目标版本 | `targetSdk=37` | 很新 |
| 权限 | 持有 `POST_PROMOTED_NOTIFICATIONS` | 九个条件之二 |
| 小米专有 | `focusType` 为 null，**没有** `miui.focus.param` | 没有走小米私有协议 |
| 自定义视图 | `contentView` 为 null | 没有自己画 |

这几乎就是一份「答案拆解」：一个 AI 助手类 APP，在小米手机上用**纯原生的实时更新**上了岛，**一个小米专有字段都没有**。这位开发者随后在自己的项目里照着实现，也贴出了上岛截图。

需要说明这条证据的边界：它是一个开发者在一台没写明型号和系统版本的小米手机上的观察，拿的是 ChatGPT 而不是 Claude Duet。但它证明了「原生实时更新在澎湃 OS 上会变成超级岛」这件事本身是成立的。

### 证据三：三星也是同样的做法

再看三星，能更确定这是「行业通行做法」而不是小米的偶然行为：

- 三星以前的「实时通知」（One UI 7）对大多数第三方 APP 不开放。Android Authority 在 2025 年 7 月的报道原话是：「Live Notifications currently doesn't work with most third-party apps」（实时通知目前对大多数第三方 APP 不起作用），但 One UI 8 会解决这个问题。
- 解决的方式就是接入安卓 16 的实时更新。谷歌在 2025 年的 I/O 大会上说三星会把实时更新整合进立即栏。SamMobile 的报道原话：「All apps using Android 16's Live Updates feature will display information in One UI 8's Now Bar」（所有使用安卓 16 实时更新功能的 APP 都会在 One UI 8 的立即栏里显示信息）。
- 在 One UI 8 的测试版里，打开一个开发者选项后，「来自兼容 APP 的实时更新开始出现在状态栏和立即栏里」，报道作者用的是谷歌官方的示例 APP 测试的。

三星的故事和小米几乎一模一样：**以前是厂商私有、要合作才能用；安卓 16 之后，厂商把自己的显眼位置接到了公共通道上。**

### 那么 Claude Duet 最可能做了什么

我看不到 Claude Duet 的源代码，所以下面是基于公开规范和上面证据的**推断**，不是确认的事实：

1. 在安装清单里声明了 `POST_NOTIFICATIONS`（安卓 13 起发通知要用户同意）和 `POST_PROMOTED_NOTIFICATIONS`（实时更新）。
2. 你在 Claude Duet 里发起一个任务时，APP 发一条通知：有标题（任务名「新闻读法与 JLPT 读解」）、正文（当前在做什么）、设为常驻、请求提升、没有自定义视图、没有染色，样式是标准样式或 `BigTextStyle` / `ProgressStyle` 之一。
3. 任务在云端进行，进度通过网络（推送或者 APP 自己保持连接）传回手机，APP 用**同一个通知编号**更新这条通知，只提醒一次、不发声音。
4. 澎湃 OS 3 看到这条通知被安卓提升，就用超级岛把它画了出来；你截图里那串字，就是岛从通知里取的标题或短文字。
5. 任务完成后，APP 撤掉这条常驻通知，岛随之消失；再发一条 `MessagingStyle` 的对话通知，带「回复」按钮，告诉你结果。

> [!tip] 你可以亲手验证这个推断
> 第八章会教你用数据线连上电脑，在 Claude Duet 有任务进行时跑一行 `dumpsys` 命令，看它的通知里有没有 `PROMOTED_ONGOING` 和 `android.requestPromotedOngoing=true`，有没有 `miui.focus.param`。看完你就不用信我，而是自己知道了。

### 我不能确认的地方

把不确定的事情单独列出来，免得你把推断当成事实：

- **Claude Duet 的内部实现**：我没有看过它的代码，也没有拆过它的通知。上面的五步是最可能的做法，不是确认的事实。
- **小米额外加了什么条件**：谷歌文档明说厂商可以加条件，但我没找到小米关于「哪些原生实时更新会上岛」的公开说明。有一个开源项目的作者在自己的议题里记录过：他原来用的 `IMPORTANCE_LOW`（低重要度）渠道「也不行——胶囊要 DEFAULT」。这和谷歌文档写的「不能是 MIN」不完全一样，可能是小米或某个版本的额外要求，也可能是那位作者的个别情况。**稳妥起见，渠道用 `IMPORTANCE_DEFAULT`，再把声音和振动关掉。**
- **岛上那行字取哪个字段**：小米没有公开说明是取标题还是取短文字。两个都设好就行。
- **小米 14 上具体的系统版本号**：我不知道你手机现在是澎湃 OS 3.0 还是 3.1，不同小版本可能有细微差别。
- **OPPO、vivo 等厂商**：它们是否、从哪个版本开始把实时更新接到流体云、原子岛上，我没找到可靠资料，所以不下结论。
- **更新频率的上限**：官方没给明确数字。安卓对同一个 APP 短时间内大量刷新通知一直有节流（太频繁的更新会被系统丢掉），所以不要每秒刷新，后面会讲怎么避免。

## 五、两条路放在一起比

| 对比项 | 小米私有路：焦点通知 / 超级岛服务 | 安卓公共路：实时更新 |
| --- | --- | --- |
| 要不要找小米 | 要：开发者认证、应用审核、场景预审、方案审核、线上验证 | 不要 |
| 时间成本 | 按官方流程，从注册到全量放开，少则数周 | 写完代码就能在自己手机上看到 |
| 覆盖哪些手机 | 只有小米，并且 OS 2 只有焦点通知、OS 3 才有岛 | 所有安卓 16 及以上、厂商接了这条通道的手机（小米、三星已经接了；原生安卓显示为状态栏胶囊） |
| 外观能定制多少 | 多：大岛分区、图片、按钮、超时时间 | 少：图标、标题、正文、短文字、进度条、按钮，外观由系统决定 |
| 代码长什么样 | 标准通知 + 一大段小米专有 JSON | 标准通知 + 几行设置 |
| 维护成本 | 模板库更新要跟着改；测试机白名单 30 天续一次 | 跟着安卓官方文档走，向前兼容 |
| 没权限时 | 按普通通知显示，或被过滤掉 | 用户关了实时更新 → 降级为普通常驻通知 |
| 适合谁 | 有专人对接小米的大公司，想要定制化大岛 | 个人开发者、中小团队、想一套代码覆盖多家厂商 |

> [!tip] 给你的结论
> 你是个人开发者，做的是自己的 APP。**直接走公共路**，私有路一行都不要写。以后哪天你的 APP 大到需要定制化大岛了，再考虑在公共路之上叠加小米私有字段（两者可以共存：小米文档里的焦点通知本身也是建立在普通安卓通知上的）。

## 六、你以前为什么做砸了

你说你「疯狂 push AI 去做这种，但是结果做的很糟糕，完全没有这个丝滑」。我看不到你当时的代码，但根据上面的规则，可以把常见的失败方式列出来，你对照着回忆一下，八成能找到自己踩的是哪个。

### 失败方式一：让 AI「画一个灵动岛」

**症状**：岛的样子是你 APP 自己设计的，颜色、圆角、动画跟系统的不一样；在不同手机上位置不对；有时候挡住了状态栏的信号和电量；动画一卡一卡的。

**原因**：你跟 AI 说「做一个像 iPhone 灵动岛一样的东西」，AI 最自然的理解是「画一个黑色圆角矩形放在屏幕顶上」。在安卓上，要在别的 APP 上面画东西，只能用**悬浮窗**（需要「显示在其他应用上层」这个敏感权限，官方叫 `SYSTEM_ALERT_WINDOW`）。这条路的问题是：

- 它不是系统状态栏的一部分，只是盖在上面的一个窗口，位置要靠猜屏幕挖孔的位置。
- 澎湃 OS 对后台悬浮窗管得很严，APP 进程稍微一被清理，悬浮窗就没了。
- 用户要手动去设置里给你开悬浮窗权限，很多人不愿意。
- 系统真正的超级岛出现时（比如来电、导航），你的假岛会和它打架。

**正确做法**：不要画。发一条标准通知，让系统画。

### 失败方式二：用了自定义通知布局（RemoteViews）

**症状**：通知能发出来，但永远只是一条普通通知，不上岛、不出胶囊。

**原因**：AI 为了「做得好看」，经常会写 `setCustomContentView`、`setCustomBigContentView`，用 `RemoteViews` 自己设计通知的版面。九个条件的第 6 条明确规定：**只要设置了自定义内容视图，就不会被提升**。官方在「不支持」那一节里还专门解释了原因：自定义通知在不同安卓版本和不同厂商手机上表现不一致，测试和体验都很难保证。

**正确做法**：删掉所有 `RemoteViews`，用标准样式。

### 失败方式三：照着网上的小米 JSON 写，但没有权限

**症状**：代码里有 `miui.focus.param`、`param_v2`、`bigIslandArea` 这些东西，看起来很专业，但手机上毫无反应。

**原因**：第二章讲过，小米的私有字段需要后台给你的 APP 开权限才生效。没权限时它会被忽略（或者根据 `filterWhenNoPermission` 直接把通知过滤掉）。AI 并不知道你有没有权限，它只会照搬示例。

**正确做法**：删掉。或者至少别指望它。

### 失败方式四：九个条件少了一个

**症状**：通知看起来一切正常，就是不上岛。

**原因**：这是最隐蔽的一种。九个条件是「全部满足」，少一个就悄无声息地失败，系统不会报错、不会弹提示。最常漏的几个：

- 没在清单里声明 `POST_PROMOTED_NOTIFICATIONS`（这个权限比较新，AI 的训练数据里可能没有）。
- 没调用 `setRequestPromotedOngoing(true)`。
- 没设 `setOngoing(true)`。
- 调了 `setColorized(true)`，想让通知有背景色。
- 通知是分组摘要。
- 渠道重要度设成了 `IMPORTANCE_MIN`（或者如前面提到的，在某些机器上 `LOW` 也可能不行）。
- 用了不在白名单里的样式，比如 `MessagingStyle`。

**正确做法**：在代码里调用 `hasPromotableCharacteristics()` 检查结构，调用 `canPostPromotedNotifications()` 检查用户是否允许，把结果打进日志。第七章的完整代码里有这一步。

### 失败方式五：编译版本或依赖版本太老

**症状**：AI 写的代码编译不过，或者 AI 说「这个方法不存在」，然后自作主张换成了别的写法（往往就是 RemoteViews 或悬浮窗）。

**原因**：`setRequestPromotedOngoing`、`ProgressStyle`、`canPostPromotedNotifications` 都要求：

- `compileSdk`（编译时使用的安卓版本）至少 36；
- `androidx.core` 至少 1.17.0。

很多 AI 编码代理生成的项目模板里，这两个版本都偏旧。版本不够，方法就找不到，AI 就开始「绕路」。

**正确做法**：先把版本升上去，再写功能。提示词里要明确写出版本号。

### 失败方式六：每次更新都发一条新通知

**症状**：岛一闪一闪的，或者通知栏里堆了一大串；每更新一次手机就响一下或震一下；锁屏上不断弹出横幅。

**原因**：

- 每次更新用了**不同的通知编号**，系统以为是新通知，于是不断新建、旧的又不删。
- 没设 `setOnlyAlertOnce(true)`，每次更新都按新通知提醒一次。
- 渠道开着声音和振动。

**正确做法**：同一件事从头到尾用**同一个通知编号**；`setOnlyAlertOnce(true)`；渠道关掉声音和振动。

### 失败方式七：更新得太频繁

**症状**：进度跳得不连贯，有时候卡住几秒才动，日志里看到更新被丢弃。

**原因**：安卓系统对同一个 APP 刷新通知的频率有节流，太快的更新会被合并或丢掉（官方文档没给实时更新单独的数字，所以不要依赖任何具体值）。比如用 AI 写了一个每 100 毫秒刷新一次的进度条，系统根本来不及画，反而显得卡。

**正确做法**：

- 进度只在「真的变了」的时候更新，比如每答完一张卡片才更新一次，而不是每秒更新。
- 倒计时、计时器交给系统走：`setWhen` + `setUsesChronometer(true)` + `setChronometerCountDown(true)`，系统会自己每秒刷新，APP 一次都不用动。这是让岛「看起来一直在动」又不耗电的关键技巧。

### 失败方式八：APP 进程被杀，岛就停了

**症状**：刚开始好好的，切到别的 APP 玩一会儿，再回来看岛，进度还停在几分钟前；或者岛还在，但点开后 APP 重新启动了，状态全丢了。

**原因**：澎湃 OS 对后台 APP 的清理比较积极。如果你的「更新通知」代码运行在一个普通的界面里或普通的后台协程里，APP 一进后台就可能被冻结或杀掉，通知就再也没人更新了。

**正确做法**（按场景选）：

- **任务在手机本地跑**（比如下载词库、导入数据）：用**前台服务**（foreground service）。前台服务是安卓给「用户能感知到的后台工作」准备的正式身份，它必须挂一条常驻通知（这条通知正好就是你的实时更新），系统轻易不会杀它。安卓 14 起前台服务要声明类型（比如下载用 `dataSync`），每种类型有自己的规定。ChatGPT 那条通知的 `FOREGROUND_SERVICE` 标记，说明它就是用前台服务挂着的。
- **任务在云端跑**（比如 Claude Duet，活是在服务器上干的）：可以由服务器在关键节点（开始、步骤变化、结束）给手机发推送，APP 收到推送后更新通知。这样 APP 不需要一直活着。
- **任务是用户在 APP 里做的**（比如背单词）：用户大部分时间就在 APP 里，APP 是活的；离开 APP 时，只要胶囊里显示的是系统走表的计时器，APP 被冻结也没关系。

### 汇总：症状对照表

| 你看到的症状 | 最可能的原因 | 去看哪一节 |
| --- | --- | --- |
| 岛的样子是自己设计的、和系统不一样 | 用了悬浮窗自己画 | 失败方式一 |
| 永远只是普通通知 | 自定义视图 / 少了九个条件之一 / 用户关了实时更新 | 失败方式二、四 |
| 代码里有一堆 `miui.focus` | 走了小米私有路但没权限 | 失败方式三 |
| AI 说方法不存在、开始绕路 | compileSdk 或 androidx.core 版本太老 | 失败方式五 |
| 岛闪烁、手机反复响 | 每次换通知编号 / 没设只提醒一次 | 失败方式六 |
| 进度卡顿、跳跃 | 刷新太频繁被节流 | 失败方式七 |
| 切出去一会儿岛就不动了 | 进程被冻结或杀掉 | 失败方式八 |

## 七、动手：在你自己的 APP 里做出来

这一章用你的日语背单词 APP 当例子，一步一步做出「复习进行中」的超级岛。每段代码后面都有大白话解释，你不需要自己写代码，但要能看懂 AI 写的东西对不对。

### 7.1 先选一个合规的场景

第一步不是写代码，而是选场景。实时更新有明确的使用规范，选错了场景，轻则被用户在设置里关掉，重则以后被厂商加的额外规则卡住。拿官方三个关键词（正在进行、用户发起、时效性强）去套你的背单词 APP：

| 候选场景 | 正在进行？ | 用户发起？ | 需要时刻关注？ | 结论 |
| --- | --- | --- | --- | --- |
| 一轮复习进行中（比如今天 50 张，已做 12 张） | 是，有开始有结束 | 是，用户点了「开始复习」 | 中等：用户离开 APP 时想知道还剩多少 | **可以**，这是本章的例子 |
| 限时测验（比如 10 分钟内答完） | 是 | 是 | 是，有倒计时 | **非常合适** |
| 下载 / 导入词库 | 是 | 是，用户点了「下载」 | 中等 | **可以**，配合前台服务 |
| 每天晚上 9 点提醒背单词 | 否，是提醒 | 否，是 APP 主动推 | 否 | **不行**，用普通通知 |
| 「今天还没背单词」 | 否 | 否 | 否 | **不行**，这是拉活跃，官方明确禁止 |
| 常驻一个「快速开始复习」入口 | 否 | — | — | **不行**，官方说用桌面小组件 |

> [!warning] 别把实时更新当成「常驻入口」
> 很多人做出实时更新之后，第一反应是「那我一直挂着，用户随时点进来」。官方明确说不要用它提供快捷入口，因为它占的是全系统最显眼、最稀缺的位置。用户一旦觉得你烦，会在设置里关掉你的实时更新，以后真有正经事你也上不去了。

### 7.2 准备工作：把版本升上去

先确认项目的几个版本号。这一步做错，后面 AI 就会「绕路」（失败方式五）。

```kotlin
// app/build.gradle.kts（模块级的构建脚本）
android {
    compileSdk = 36            // 编译时用安卓 16 的接口，才找得到新方法

    defaultConfig {
        minSdk = 26            // 最低支持安卓 8.0（通知渠道从这一版开始），按你自己的情况定
        targetSdk = 36         // 告诉系统「我按安卓 16 的规矩做事」
    }
}

dependencies {
    implementation("androidx.core:core-ktx:1.17.0")   // 1.17.0 或更高都行
}
```

逐行解释：

- `compileSdk = 36`：编译时拿安卓 16 的「字典」来查方法名。字典太老，就查不到 `setShortCriticalText` 这些新词。
- `minSdk = 26`：最低能装在哪个版本的安卓上。不影响实时更新本身，旧手机上只是不会上岛（第 7.10 节讲降级）。
- `targetSdk = 36`：告诉系统你的 APP 已经按安卓 16 的规则适配过。官方文档没写实时更新有 `targetSdk` 门槛，但被拆开的 ChatGPT 是 37，保持新一点更稳。
- `androidx.core` 1.17.0：这是谷歌官方的兼容库。更新日志原文是「添加了 `NotificationCompat.ProgressStyle` 和 `NotificationCompat.Builder.setRequestPromotedOngoing()`」。用它的好处是：同一套代码在安卓 16 上走新功能，在旧版本上自动退回老样子，不用你到处写「如果版本大于多少」。

然后在安装清单里声明权限：

```xml
<!-- app/src/main/AndroidManifest.xml -->
<manifest xmlns:android="http://schemas.android.com/apk/res/android">

    <!-- 安卓 13 起，发任何通知都要用户点「允许」 -->
    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />

    <!-- 实时更新：普通权限，写上就有，不会弹窗问用户 -->
    <uses-permission android:name="android.permission.POST_PROMOTED_NOTIFICATIONS" />

    <application ...>
        <!-- 通知上的「结束复习」按钮点下去由它处理，不对外开放 -->
        <receiver
            android:name=".live.EndSessionReceiver"
            android:exported="false" />
    </application>
</manifest>
```

解释：`POST_NOTIFICATIONS` 是「运行时权限」，要在 APP 运行时弹窗让用户点允许；`POST_PROMOTED_NOTIFICATIONS` 是「普通权限」，写在清单里安装时就自动有了，用户不会看到弹窗。但用户可以事后在系统设置里**针对你的 APP 关掉实时更新**，所以代码里还要检查（7.4 节）。

### 7.3 第一步：建一个通知渠道

**直觉**：通知渠道就像电视台的「频道」。同一个 APP 可以开好几个频道：「复习进行中」一个频道，「复习完成」一个频道，「每日提醒」一个频道。用户可以在系统设置里单独关掉某个频道，比如只关提醒、不关复习进度。每个频道有自己的「重要程度」，决定会不会响、会不会弹横幅。

```kotlin
// live/StudyLiveUpdate.kt（这一章的代码都放在这个文件里）
object StudyLiveUpdate {

    const val CHANNEL_ONGOING = "study_ongoing"   // 「复习进行中」频道
    const val CHANNEL_RESULT = "study_result"     // 「复习完成」频道
    const val ID_ONGOING = 1001                   // 进行中那条通知的编号，从头到尾不变
    const val ID_RESULT = 1002

    fun ensureChannels(context: Context) {
        val ongoing = NotificationChannelCompat.Builder(
            CHANNEL_ONGOING,
            NotificationManagerCompat.IMPORTANCE_DEFAULT   // 不能是 MIN；用 DEFAULT 最稳
        )
            .setName("进行中的复习")
            .setDescription("你开始复习后，进度显示在状态栏、超级岛和锁屏上")
            .setSound(null, null)          // 不响
            .setVibrationEnabled(false)    // 不震
            .setShowBadge(false)           // 桌面图标上不显示小红点
            .build()

        val result = NotificationChannelCompat.Builder(
            CHANNEL_RESULT,
            NotificationManagerCompat.IMPORTANCE_DEFAULT
        )
            .setName("复习结果")
            .setDescription("一轮复习结束后的小结")
            .build()

        NotificationManagerCompat.from(context).createNotificationChannels(listOf(ongoing, result))
    }
}
```

解释：

- `IMPORTANCE_DEFAULT`：九个条件之九只说「不能是 MIN」，但前面提到有开发者在小米上发现 `LOW` 也不行，所以直接用 `DEFAULT`，再用下面两行把声音和振动关掉。这样既满足条件，又不打扰。
- `setSound(null, null)`、`setVibrationEnabled(false)`：频道级别的静音。配合后面通知上的 `setOnlyAlertOnce(true)`，就不会出现「每更新一次响一下」。
- 一个坑：**频道一旦创建，它的重要程度就由用户说了算，代码再改也改不动**。如果你以前已经建过一个 `LOW` 的同名频道，现在改代码没用，要换一个新的频道编号（比如从 `study_ongoing` 换成 `study_ongoing_v2`）。这个坑在上面那位开发者的议题里也提到了。
- `ensureChannels` 在 APP 启动时调一次就行，重复调用没有副作用。

### 7.4 第二步：要通知权限，并检查实时更新开关

```kotlin
// 在你的 MainActivity（或开始复习的那个界面）里
class MainActivity : ComponentActivity() {

    // 弹「允许发送通知吗？」的系统对话框，用户选完会回调这里
    private val askNotificationPermission =
        registerForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
            startStudySession(showLiveUpdate = granted)
        }

    fun onStartReviewClicked() {
        val needAsk = Build.VERSION.SDK_INT >= 33 &&
            ContextCompat.checkSelfPermission(
                this, Manifest.permission.POST_NOTIFICATIONS
            ) != PackageManager.PERMISSION_GRANTED

        if (needAsk) {
            askNotificationPermission.launch(Manifest.permission.POST_NOTIFICATIONS)
        } else {
            startStudySession(showLiveUpdate = true)
        }
    }
}
```

解释：用户第一次点「开始复习」时，如果还没给通知权限，就弹系统对话框问一次。**不管用户同不同意，复习都照常开始**，只是不同意就不显示通知。不要因为用户拒绝了就不让他用 APP 的主功能。

再检查用户有没有允许你的实时更新：

```kotlin
object StudyLiveUpdate {
    // ……接上面……

    /** 用户是否允许本 APP 显示实时更新（安卓 16 以下一律返回 false） */
    fun canPromote(context: Context): Boolean =
        NotificationManagerCompat.from(context).canPostPromotedNotifications()

    /** 打开系统里「允许实时更新」的设置页；有的手机没有这个页面，就退回普通通知设置 */
    fun openPromotionSettings(activity: Activity) {
        val pkg = activity.packageName
        if (Build.VERSION.SDK_INT >= 36) {
            try {
                activity.startActivity(
                    Intent(Settings.ACTION_APP_NOTIFICATION_PROMOTION_SETTINGS)
                        .putExtra(Settings.EXTRA_APP_PACKAGE, pkg)
                )
                return
            } catch (e: ActivityNotFoundException) {
                // 这台手机没有这个设置页，往下走
            }
        }
        activity.startActivity(
            Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS)
                .putExtra(Settings.EXTRA_APP_PACKAGE, pkg)
        )
    }
}
```

解释：

- `canPostPromotedNotifications()` 同时检查两件事：清单里有没有声明权限、用户有没有在设置里关掉。官方建议在依赖实时更新之前先调它。
- 如果返回 `false`，**不要反复弹窗催用户**。可以在复习界面上放一行小字「想在状态栏看到进度？去开启」，用户点了再调 `openPromotionSettings`。
- 官方文档特别提醒：有的手机没有对应的设置页面，所以要 `try/catch` 住 `ActivityNotFoundException`，否则 APP 会直接崩溃。小米有没有这个页面，我没有查到，以你手机上实际跳转的结果为准。

### 7.5 第三步：搭通知本体（满足九个条件）

这是核心。先把「一条合格的实时更新」搭出来，进度条下一节再加。

```kotlin
/** 一轮复习当前的状态 */
data class SessionState(
    val deckName: String,   // 词库名，比如「N3 动词」
    val done: Int,          // 已复习张数
    val total: Int,         // 本轮总张数
    val correct: Int,       // 答对张数
)

object StudyLiveUpdate {
    // ……接上面……

    fun buildOngoing(context: Context, s: SessionState): Notification {
        // 点通知本体：回到 APP（不要新开一个界面）
        val openApp = PendingIntent.getActivity(
            context, 0,
            Intent(context, MainActivity::class.java)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP),
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT
        )
        // 点「结束复习」按钮：交给 EndSessionReceiver 处理
        val endSession = PendingIntent.getBroadcast(
            context, 1,
            Intent(context, EndSessionReceiver::class.java),
            PendingIntent.FLAG_IMMUTABLE
        )
        // 用户把这条通知划掉时，系统会通知 EndSessionReceiver（带一个标记）
        val dismissed = PendingIntent.getBroadcast(
            context, 2,
            Intent(context, EndSessionReceiver::class.java).putExtra("dismissed", true),
            PendingIntent.FLAG_IMMUTABLE
        )

        return NotificationCompat.Builder(context, CHANNEL_ONGOING)
            .setSmallIcon(R.drawable.ic_stat_cards)                 // 状态栏小图标：单色、透明背景
            .setContentTitle("复习中 ${s.done}/${s.total}")          // 条件 5：必须有标题
            .setContentText("${s.deckName} · 还剩 ${s.total - s.done} 张")
            .setOngoing(true)                                        // 条件 4：常驻
            .setRequestPromotedOngoing(true)                         // 条件 3：举手申请提升
            .setOnlyAlertOnce(true)                                  // 只在第一次提醒，之后更新都静悄悄
            .setSilent(true)
            .setCategory(NotificationCompat.CATEGORY_PROGRESS)       // 告诉系统这是「进度」类
            .setContentIntent(openApp)
            .setDeleteIntent(dismissed)
            .addAction(R.drawable.ic_stop, "结束复习", endSession)
            // 注意下面这些「不要写」：
            // .setCustomContentView(...)   ← 条件 6：一写就失去资格
            // .setColorized(true)          ← 条件 8：一写就失去资格
            // .setGroupSummary(true)       ← 条件 7：一写就失去资格
            .build()
    }
}
```

逐段解释：

- **三个 `PendingIntent`**：可以理解为「交给系统的遥控器」。用户点通知时，系统按下第一个遥控器（打开 APP）；点按钮时按第二个（结束复习）；划掉时按第三个（告诉你「用户不想看了」）。`FLAG_IMMUTABLE` 是安卓 12 起的安全要求，意思是「这个遥控器别人不能改」，AI 有时会漏写，漏写在新系统上会直接崩溃。
- **小图标** `ic_stat_cards`：状态栏和岛上显示的图标，必须是**单色、透明背景**的简单图形。如果直接用彩色的 APP 图标，在很多手机上会显示成一个白色方块。
- **标题**里直接带进度数字（「复习中 12/50」），这样即使某个厂商的岛只取标题，也能看到进度。
- `setOnlyAlertOnce(true)` + `setSilent(true)`：保证后面每次更新都不响不震不弹横幅（失败方式六）。ChatGPT 那条通知里同样有 `ONLY_ALERT_ONCE` 和 `SILENT`。
- `CATEGORY_PROGRESS`：给系统的一个分类提示，表示这是进度类通知。
- `addAction`：通知上的按钮。实时更新允许有按钮，官方还举了外卖「加一道菜」「给小费」的例子。按钮不要超过两三个。
- 那三行被注释掉的「不要写」：建议你把这几行注释**原样保留**在代码里，下次 AI 改代码时看到会知道不能加。

### 7.6 第四步：用 ProgressStyle 加进度条

**直觉**：普通通知的进度条只是一根条子。安卓 16 的「进度型通知」（`ProgressStyle`）是一根可以**分段、打点、带一个小图标在上面跑**的条子。打车 APP 用它画「司机出发 → 接到你 → 到达」：每一段一个颜色，每个关键节点一个点，小车图标沿着条子往前走。

对背单词来说，可以这样设计：

- **分段**：一轮复习分成「新词」「复习」「难缠的词」三段，每段长度等于这一类的张数。
- **打点**：在每一段结束的位置打一个点。
- **跑动的小图标**：一张卡片的小图标，表示你现在复习到哪了。

```kotlin
object StudyLiveUpdate {
    // ……接上面……

    fun progressStyle(context: Context, newCount: Int, reviewCount: Int, hardCount: Int, done: Int) =
        NotificationCompat.ProgressStyle()
            .setStyledByProgress(true)   // 已走过的部分实心、没走到的部分变淡
            .setProgressSegments(
                listOf(
                    NotificationCompat.ProgressStyle.Segment(newCount).setColor(Color.parseColor("#4C8BF5")),
                    NotificationCompat.ProgressStyle.Segment(reviewCount).setColor(Color.parseColor("#34A853")),
                    NotificationCompat.ProgressStyle.Segment(hardCount).setColor(Color.parseColor("#F29900")),
                )
            )
            .setProgressPoints(
                listOf(
                    NotificationCompat.ProgressStyle.Point(newCount),                 // 新词做完
                    NotificationCompat.ProgressStyle.Point(newCount + reviewCount),   // 复习做完
                )
            )
            .setProgressTrackerIcon(IconCompat.createWithResource(context, R.drawable.ic_tracker_card))
            .setProgress(done)
}
```

然后在 `buildOngoing` 里加一行 `.setStyle(progressStyle(...))`。

解释：

- **进度条的总长度 = 各段长度加起来**。比如新词 10、复习 30、难缠 10，总长就是 50，`setProgress(12)` 表示走到第 12 张。所以你不用自己算百分比，直接用张数。
- `setStyledByProgress(true)`：走过的部分颜色正常，没走到的部分自动变淡，一眼看出进度。
- **颜色**只在通知展开后的进度条上用，不影响「不能 colorized」那条规则（那条说的是整条通知的背景色）。
- `setProgressTrackerIcon`：在条子上跑的小图标。可以随状态换，比如答错太多时换成一个皱眉的卡片。官方文档说「可以动态更新」。
- 进度暂时不确定（比如刚开始还在加载卡片）时，用 `setProgressIndeterminate(true)`，同时正文写「正在准备卡片…」，不要显示空白（官方的「Thinking...」原则）。
- **在旧版本上会怎样**：`NotificationCompat.ProgressStyle` 是兼容库提供的，在安卓 16 以下的手机上会退回成普通的一根进度条或干脆不显示分段，不会崩溃。你只需要在安卓 16 的手机上验证效果。

> [!example] 官方示例里的打车进度条
> 谷歌官方「进度型通知」页面的示例代码，就是一个打车进度条：四段（黑、黄、白、蓝，代表不同路况），两个点（红色是上车点，绿色是目的地），一辆红色小车图标在上面跑，当前进度 456。你的背单词版本只是把「路况」换成了「卡片类型」。

### 7.7 第五步：胶囊里的那一行短字

岛或胶囊的空间非常小。你需要决定「只能显示一个信息时，显示什么」。两个选择：

**方案 A：显示进度（适合「复习 50 张」这种按数量的任务）**

胶囊显示「12/50」。用 `setShortCriticalText`。

```kotlin
/**
 * 给通知加上胶囊短文字。
 * 如果你用的 androidx.core 版本里 NotificationCompat.Builder 已经有 setShortCriticalText，
 * 直接在 Builder 上调用即可，不需要这个函数。
 * 否则用平台接口：安卓 16（API 36）起，Notification.Builder 有 setShortCriticalText。
 */
fun withShortCriticalText(context: Context, n: Notification, text: String): Notification {
    if (Build.VERSION.SDK_INT < 36) return n               // 旧系统没有胶囊，原样返回
    return Notification.Builder.recoverBuilder(context, n)  // 把已经建好的通知「还原」成可修改的 Builder
        .setShortCriticalText(text)
        .build()
}
```

解释：`setShortCriticalText` 是安卓 16 平台加的方法（API 差异表确认）。兼容库里有没有同名方法，取决于你用的 `androidx.core` 版本，我没能从官方页面确认，所以给了一个两种情况都能用的写法：先用兼容库建好通知，再在安卓 16 上「还原」成平台的 Builder 补上这一项。让 AI 实现时，叫它先查一下自己的依赖版本里有没有，有就用简单写法。

文字要短：官方胶囊最宽 96dp，**少于 7 个字符一定能完整显示**。「12/50」是 5 个字符，正好。「还剩38张」也行，但不要写「复习进行中，已完成 12 张」。

**方案 B：显示倒计时（适合「10 分钟限时测验」）**

胶囊显示「9:42」并且每秒自己往下走。**这是让岛「活起来」又不费电的关键技巧**：

```kotlin
val endsAt = System.currentTimeMillis() + 10 * 60 * 1000L   // 10 分钟后结束

NotificationCompat.Builder(context, CHANNEL_ONGOING)
    // ……前面那些设置……
    .setWhen(endsAt)                  // 结束时刻
    .setShowWhen(true)
    .setUsesChronometer(true)         // 用系统计时器显示
    .setChronometerCountDown(true)    // 倒着数
    .build()
```

解释：这几行的意思是「我告诉系统结束时间是几点几分，剩下的你自己数」。系统每秒刷新胶囊上的数字，**你的 APP 一行代码都不用跑，哪怕 APP 已经被系统冻结了，倒计时也照样走**。官方文档原话：用这两个方法可以在胶囊里显示计时器，只要时间为正就会一直显示。

这就是「丝滑」的另一个秘密：**看起来每秒都在动的东西，其实是系统在动，APP 根本没出力**。你以前如果是用一个每秒触发的定时器去刷新通知，那不仅会被节流、卡顿，还会在 APP 被冻结后停住。

> [!tip] 方案 A 和 B 选一个
> 同时设置短文字和计时器时，胶囊优先显示哪一个，官方文档没有写死，各家厂商也可能不同。为了结果可预期，一条通知里只用一种。

### 7.8 第六步：更新、结束、用户划掉

**更新**：用**同一个编号**再发一次就是更新。

```kotlin
object StudyLiveUpdate {
    // ……接上面……

    private var userDismissed = false   // 用户这一轮划掉过，就不再发（官方要求）

    /** 发出或更新「复习进行中」通知 */
    fun show(context: Context, s: SessionState) {
        if (userDismissed) return
        if (Build.VERSION.SDK_INT >= 33 &&
            ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS)
            != PackageManager.PERMISSION_GRANTED
        ) return                                        // 用户没给通知权限：安静地什么都不做

        var n = buildOngoing(context, s)
        n = withShortCriticalText(context, n, "${s.done}/${s.total}")

        if (Build.VERSION.SDK_INT >= 36) {
            // 调试用：把「结构是否合格」「用户是否允许」打到日志里
            Log.d("LiveUpdate", "结构合格=${n.hasPromotableCharacteristics()}, 用户允许=${canPromote(context)}")
        }
        NotificationManagerCompat.from(context).notify(ID_ONGOING, n)
    }
}
```

在你的复习界面里，**每答完一张卡片**调用一次 `StudyLiveUpdate.show(context, 新状态)`。不要用定时器每秒调。

**结束**：撤掉常驻通知，换一条普通的结果通知。

```kotlin
object StudyLiveUpdate {
    // ……接上面……

    fun finish(context: Context, s: SessionState) {
        val nm = NotificationManagerCompat.from(context)
        nm.cancel(ID_ONGOING)          // 岛消失

        if (!canPostNotifications(context)) return
        val result = NotificationCompat.Builder(context, CHANNEL_RESULT)
            .setSmallIcon(R.drawable.ic_stat_cards)
            .setContentTitle("复习完成")
            .setContentText("${s.deckName}：${s.total} 张，答对 ${s.correct} 张")
            .setAutoCancel(true)                       // 点一下就消失
            .setTimeoutAfter(30 * 60 * 1000L)          // 30 分钟没人看也自动消失
            .build()
        nm.notify(ID_RESULT, result)
        userDismissed = false                          // 下一轮重新允许显示
    }

    private fun canPostNotifications(context: Context) =
        Build.VERSION.SDK_INT < 33 ||
            ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) ==
            PackageManager.PERMISSION_GRANTED

    fun markDismissed() { userDismissed = true }
}
```

**处理按钮和划掉**：

```kotlin
class EndSessionReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        if (intent.getBooleanExtra("dismissed", false)) {
            StudyLiveUpdate.markDismissed()          // 用户划掉了：这一轮不再弹回来
        } else {
            StudySessionRepository.endCurrent(context) // 用户点了「结束复习」：交给你的业务代码收尾
        }
    }
}
```

解释：

- 「结束时撤掉、再发一条普通通知」就是 Claude Duet 的做法（第一章的生命周期）。结果通知**不要**设成常驻、**不要**请求提升，它是消息不是进行中的事。
- `setTimeoutAfter`：让结果通知过一段时间自己消失，不会在用户的通知栏里堆积。
- 「用户划掉了就不再发」是官方明确的要求：「不要重新发布用户已经划掉的实时更新」。上面用一个简单变量记住；如果你的复习可能跨越 APP 重启，就把这个标记存到本地数据库里。
- `StudySessionRepository.endCurrent` 是你 APP 里本来就有的「结束本轮复习」的逻辑，这里只是示意，名字按你项目实际的来。

### 7.9 第七步：让更新不断——什么时候需要前台服务

复习这个场景，用户大部分时间在 APP 里答题，APP 是活着的；离开 APP 时用方案 A 的进度停在原地、方案 B 的倒计时由系统走，**都不需要前台服务**。这是最省事的情况。

但如果是「下载 2000 个单词的音频」这种**用户离开 APP 后还要继续在手机上跑**的任务，就需要前台服务，否则澎湃 OS 很可能在几分钟内把你的下载冻结掉（失败方式八）。

**直觉**：前台服务相当于 APP 向系统登记「我正在为用户做一件他知道的事，请别杀我」，登记的凭证就是一条常驻通知。这条通知正好可以直接做成实时更新，一举两得。

```xml
<!-- AndroidManifest.xml 追加 -->
<uses-permission android:name="android.permission.FOREGROUND_SERVICE" />
<uses-permission android:name="android.permission.FOREGROUND_SERVICE_DATA_SYNC" />

<application ...>
    <service
        android:name=".live.DeckDownloadService"
        android:foregroundServiceType="dataSync"
        android:exported="false" />
</application>
```

```kotlin
class DeckDownloadService : Service() {

    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        // 1. 先挂上通知，登记成前台服务（必须很快做，几秒内不做系统会报错）
        val first = StudyLiveUpdate.buildDownload(this, percent = 0)
        ServiceCompat.startForeground(
            this, StudyLiveUpdate.ID_DOWNLOAD, first,
            ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC
        )

        // 2. 在后台线程里下载，进度每变化 5% 才更新一次通知
        scope.launch {
            var lastShown = 0
            DeckDownloader.download { percent ->
                if (percent - lastShown >= 5 || percent == 100) {
                    lastShown = percent
                    NotificationManagerCompat.from(this@DeckDownloadService)
                        .notify(StudyLiveUpdate.ID_DOWNLOAD, StudyLiveUpdate.buildDownload(this@DeckDownloadService, percent))
                }
            }
            // 3. 下载完：撤掉前台身份和通知，停止服务
            ServiceCompat.stopForeground(this@DeckDownloadService, ServiceCompat.STOP_FOREGROUND_REMOVE)
            stopSelf()
        }
        return START_NOT_STICKY
    }

    override fun onDestroy() { scope.cancel() }
    override fun onBind(intent: Intent?): IBinder? = null
}
```

解释：

- `foregroundServiceType="dataSync"`：安卓 14 起，前台服务必须声明自己是哪一类（下载同步、媒体播放、定位等），并单独声明对应权限 `FOREGROUND_SERVICE_DATA_SYNC`。类型和实际做的事要对得上，不要为了「保活」乱填。
- `ServiceCompat.startForeground`：兼容库提供的写法，自动处理不同安卓版本的差异。
- 「每变化 5% 才更新」：避免刷新太频繁被节流（失败方式七）。
- `buildDownload` 是仿照 `buildOngoing` 写的另一个函数：标题「正在下载 N3 音频」，`ProgressStyle` 一段、总长 100，`setProgress(percent)`，短文字「38%」。
- 一个限制：据我所知，安卓 15 起「数据同步」类前台服务每天累计运行时间有上限（大约 6 小时）。下载词库远用不到，但别拿它做长期常驻。
- **云端任务**（像 Claude Duet 那样活在服务器上干）则是另一种思路：服务器在「开始」「步骤变化」「完成」这几个时刻给手机发推送，APP 被推送唤醒后更新通知。这需要你有服务器和推送通道，你的背单词 APP 目前用不上，知道有这条路就行。

### 7.10 老版本和别家手机：优雅降级

**直觉**：优雅降级的意思是「新功能能用就用，用不了就退回一个也能接受的样子，绝不崩溃、绝不出怪样子」。

你的这套代码在不同手机上的表现：

| 手机情况 | 会发生什么 | 你要做什么 |
| --- | --- | --- |
| 小米 14，澎湃 OS 3（安卓 16），用户允许实时更新 | 上超级岛、锁屏显示、通知栏顶部 | 无 |
| 同上，但用户关了你的实时更新 | 变成一条普通常驻通知，带进度条 | 在 APP 里用一行小字提示可以去开启，不要催 |
| 原生安卓 16（Pixel 或模拟器） | 状态栏左上角出现胶囊，显示短文字 | 无 |
| 三星 One UI 8（安卓 16） | 按报道，显示在立即栏和状态栏 | 无，我没有实测 |
| OPPO、vivo 等安卓 16 机型 | 是否上流体云、原子岛未确认 | 至少会显示为通知栏里的实时更新 |
| 澎湃 OS 2 或更老（安卓 15 及以下） | 普通常驻通知 + 普通进度条，不上岛 | 无，兼容库自动处理 |
| 用户没给通知权限 | 什么都不显示，复习照常 | 无 |

**不要**为了让老手机也「上岛」去叠加小米私有字段或悬浮窗。降级成一条干净的普通通知，比一个半残的假岛好得多。

### 7.11 把它们放在一起：完整的调用顺序

1. APP 启动：`StudyLiveUpdate.ensureChannels(context)`。
2. 用户点「开始复习」：检查并请求通知权限（7.4）。
3. 复习开始：`StudyLiveUpdate.show(context, 初始状态)` → 岛出现。
4. 每答完一张：`StudyLiveUpdate.show(context, 新状态)` → 岛上数字变化。
5. 用户点通知上的「结束复习」或者做完最后一张：`StudyLiveUpdate.finish(context, 最终状态)` → 岛消失，出现结果通知。
6. 用户中途划掉通知：`markDismissed()`，这一轮不再弹回。

### 7.12 进阶：像 Claude Duet 那样做一个「AI 任务」的实时更新

你以后很可能会做 AI 相关的 APP（你本来就在往这个方向走）。背单词的例子是「进度精确可数」的任务，而 AI 任务的特点正好相反：**做到哪一步了说不清，要花多久也说不清，中途还可能停下来等用户**。这一节专门讲这类任务怎么设计，因为它最接近你在截图里看到的东西。

**第一步：画出状态，而不是画进度条。** 一个 AI 任务通常会经过这些状态，每个状态在通知上显示什么、要不要挂在岛上，可以先用一张表定下来：

| 状态 | 是否常驻 + 请求提升 | 标题 | 正文 | 胶囊 / 岛上的字 | 按钮 |
| --- | --- | --- | --- | --- | --- |
| 排队中 | 是 | 任务名 | 「排队中…」 | 任务名或「排队」 | 取消 |
| 进行中 | 是 | 任务名 | 当前步骤，比如「正在查资料」「正在写第 3 节」 | 任务名或步骤的两三个字 | 取消 |
| 等你确认 | **否**，改成普通通知 | 「需要你确认」 | 要确认什么 | 不上岛 | 打开 |
| 完成 | **否**，撤掉常驻，另发对话通知 | 「Claude」或你的助手名 | 结果摘要 | 不上岛 | 回复 |
| 失败 | **否**，撤掉常驻，另发普通通知 | 「任务没完成」 | 原因一句话 | 不上岛 | 重试 |

为什么「等你确认」不上岛？因为这时候任务**停了**，不再是「正在进行」，而是「在等你」。这是一条需要用户行动的消息，用一条会响一下的普通通知更合适。官方的「正在进行」标准在这里会帮你做出更好的设计判断：岛只留给「在动的事」。

**第二步：样式选 `BigTextStyle`，不用进度条。** AI 任务的步骤描述往往一行放不下，`BigTextStyle` 允许通知展开后显示多行文字，而且它在九个条件的样式白名单里。拆出来的 ChatGPT 通知用的正是它：标题是会话名，正文是当前步骤，外加一个按钮。不要为了「看起来有进度」去编一个假的百分比，用户很快会发现进度条在 90% 停了五分钟，反而不信任你。

**第三步：进度从哪来。** 活在服务器上干，手机上的 APP 要知道「现在到哪一步了」，有三种办法，按可靠程度排：

1. **服务器推送**：服务器在每次状态变化时给手机发一条推送，APP 收到后更新通知。APP 不需要一直活着。缺点是你需要服务器和推送通道（在国内，没有谷歌服务的手机还要接各厂商的推送，这又是另一个话题）。
2. **前台服务保持连接**：APP 开一个前台服务，一直和服务器保持连接，收到状态变化就更新通知。ChatGPT 那条通知带着 `FOREGROUND_SERVICE` 标记，说明它至少用了前台服务。缺点是费电，而且前台服务类型要选对。
3. **APP 在前台时才更新**：用户离开 APP 后通知就停在最后一个状态。最简单，但用户切出去之后看到的可能是过时信息。如果用这种办法，正文要写成不会过时的话，比如「正在写文档，完成后会通知你」，而不是「正在写第 3 节」。

**第四步：短文字写什么。** 岛和胶囊只有一行，AI 任务的标题往往很长（比如你截图里的「新闻读法与 JLPT 读解」就被截断了）。两个思路：

- 让标题本身短：任务开始时让 AI 顺便生成一个 6 个字以内的短名字，专门给胶囊用。
- 短文字放状态而不是名字：比如「查资料」「写作中」「快好了」，名字留给展开后的标题。

哪种更好取决于用户同时有几个任务：只有一个任务时，状态更有用；可能同时有好几个任务时，名字更有用，否则用户分不清是哪个任务在「写作中」。

**第五步：同时有多个任务怎么办。** 每个任务一条通知，各用各的编号；**不要**做一个「你有 3 个任务在进行」的汇总通知去上岛，因为分组摘要本身就不能被提升（条件 7）。系统和厂商会自己决定岛上显示哪一个（小米的岛有自己的排队和轮换逻辑）。如果任务很多，可以考虑只让用户「最近一次发起的」那个任务请求提升，其他的作为普通常驻通知，避免抢占用户的注意力。

> [!example] 对照你截图里的 Claude Duet
> 用这一节的框架回看你的截图：岛上是任务名（「新闻读法与 JLPT 读解」），没有进度条（AI 任务说不清百分比），任务完成后岛消失、换成一条带「回复」按钮的对话通知（「完成」状态不上岛）。它的设计跟这张状态表几乎一一对应。你要做的，就是把这张表先跟 AI 对齐，再让它写代码。

## 八、在你的小米 14 上测试

### 8.1 打开开发者选项和 USB 调试

要在电脑上安装调试版、看日志、跑检查命令，需要先打开手机的开发者模式。澎湃 OS 的菜单名称可能随版本略有不同，大致路径是：

1. 设置 → 我的设备 → 全部参数（或「全部参数与信息」）→ 连续点「OS 版本」那一行七次左右，直到提示已进入开发者模式。
2. 设置 → 更多设置 → 开发者选项 → 打开「USB 调试」。
3. 小米手机还有「USB 安装」和「USB 调试（安全设置）」两个开关，第一次从电脑装 APP 时一般要打开，通常需要插着 SIM 卡并登录小米账号。
4. 用数据线连电脑，手机上弹出「允许 USB 调试吗？」，点允许。

如果你不想插线，也可以用开发者选项里的「无线调试」，Android Studio 里有扫码配对的入口。

在电脑上（装了 Android Studio 就有 `adb` 这个命令行工具）确认连上了：

```bash
adb devices
```

能看到一行设备编号后面写着 `device`，就说明连好了。

### 8.2 先验证 Claude Duet 的做法（顺便验证我的推断）

这一步不需要你写任何代码，就能亲眼看到 Claude Duet 到底用的是哪条路。

1. 在 Claude Duet 里让 Claude 做一件要花几分钟的事，确认超级岛出现。
2. 找到 Claude Duet 的包名（包名是 APP 在系统里的身份证号，我不知道它的确切包名，所以用搜索）：

```bash
# macOS / Linux
adb shell pm list packages | grep -i claude
# Windows（命令提示符）
adb shell pm list packages | findstr /i claude
```

3. 趁岛还在，把所有通知的详细信息导出到电脑上的一个文件里：

```bash
adb shell dumpsys notification --noredact > notif.txt
```

4. 用记事本或 VS Code 打开 `notif.txt`，搜索第 2 步找到的包名，找到它那条正在进行的通知，看这几项：

| 搜什么 | 如果找到 | 说明 |
| --- | --- | --- |
| `PROMOTED_ONGOING` | 在 `flags=` 那一行里 | 系统提升了它，走的是实时更新 |
| `requestPromotedOngoing=true` | 在 extras 里 | APP 主动申请了提升 |
| `shortCriticalText` | 在 extras 里 | 胶囊短文字是什么 |
| `template=` | 后面跟着 `BigTextStyle`、`ProgressStyle` 等 | 它用的哪种样式 |
| `miui.focus.param` | 如果**找不到** | 没有走小米私有路 |
| `contentView=null` | 如果是 null | 没有自定义视图 |

如果看到的跟第四章拆 ChatGPT 的结果类似，那我的推断就被你亲手证实了。如果看到了 `miui.focus.param`，那说明 Claude Duet 也申请了小米的权限，我的推断就错了，请以你看到的为准。

> [!warning] notif.txt 里有你的隐私
> `--noredact` 的意思是「不打码」，导出的文件里有你手机上所有通知的完整内容，包括聊天消息、验证码。看完就删掉，不要发给别人，也不要传到 GitHub 上。

### 8.3 用同样的方法检查你自己的 APP

装上你改好的调试版，开始一轮复习，然后：

1. 先看 Android Studio 的 Logcat，过滤 `LiveUpdate`，看 7.8 节打的那行日志：`结构合格=true, 用户允许=true` 才对。
   - `结构合格=false`：九个条件没满足，回到第三章那张表逐条对照。
   - `用户允许=false`：去系统设置里打开你 APP 的实时更新，或者清单里漏写了权限。
2. 两个都是 `true` 但还是不上岛：跑一次 `dumpsys`，搜你自己的包名，看 `flags` 里有没有 `PROMOTED_ONGOING`。
   - 有，但小米不显示：可能是小米的额外条件（比如渠道重要度），先把渠道换成新编号、`IMPORTANCE_DEFAULT` 再试。
   - 没有：说明安卓本身没提升，仍然是条件问题。

### 8.4 测试清单：逐项过一遍

| # | 操作 | 期望结果 |
| --- | --- | --- |
| 1 | 开始复习，回到桌面 | 超级岛出现，图标是你的小图标，文字是「12/50」或标题 |
| 2 | 连答 5 张 | 岛上数字跟着变，手机不响不震，没有横幅弹出 |
| 3 | 下拉通知栏 | 你的通知排在最顶上，默认展开，能看到分段进度条和「结束复习」按钮 |
| 4 | 锁屏 | 锁屏上能看到这条实时更新 |
| 5 | 点岛或通知本体 | 回到 APP 的复习界面，没有新开一个重复的界面 |
| 6 | 点「结束复习」 | 岛消失，出现「复习完成」普通通知 |
| 7 | 中途在通知栏把它划掉（如果系统允许） | 这一轮不再弹回来 |
| 8 | 用方案 B 开一个 2 分钟限时测验，切到别的 APP 等 1 分钟 | 倒计时一直在走 |
| 9 | 系统设置里关掉你的实时更新，再开始复习 | 退回成一条普通常驻通知，APP 不崩溃 |
| 10 | 系统设置里关掉你的通知权限，再开始复习 | 什么通知都没有，复习照常 |
| 11 | 在 Android Studio 里开一个安卓 15 的模拟器跑一遍 | 普通通知 + 普通进度条，不崩溃 |
| 12 | 在 Android Studio 里开一个安卓 16 的模拟器跑一遍 | 状态栏左上角出现原生胶囊 |
| 13 | 开着复习，从最近任务里把 APP 划掉 | 看看通知是否还在；如果你希望 APP 被关时岛也消失，在 APP 关闭的逻辑里调用 `finish` |
| 14 | 下载词库时锁屏 5 分钟（如果你做了前台服务） | 回来时进度在继续 |

> [!tip] 为什么要在原生安卓模拟器上也测
> 小米的岛是小米画的，样式可能和规范描述的不一样。原生安卓模拟器上的胶囊是「标准答案」，用它来判断问题出在你的代码还是出在厂商的显示。如果模拟器上有胶囊、小米上没有岛，问题多半在小米的额外条件或者系统设置上，而不是你的代码。反过来，如果模拟器上也没有胶囊，那就别去怀疑小米了，先回到九个条件那张表，一条一条对，问题一定在你自己的代码里。身边如果有朋友用三星或其他品牌的安卓 16 手机，也可以请他们装一下调试版看看，顺便弄清楚那些厂商到底怎么显示。

## 九、检查清单

做完之后，对照这张清单逐项打勾（这张清单你也可以直接贴给 AI，让它自查）：

**版本与配置**

- [ ] `compileSdk` ≥ 36，`targetSdk` 是 36 或更高
- [ ] `androidx.core` ≥ 1.17.0
- [ ] 清单里有 `POST_NOTIFICATIONS` 和 `POST_PROMOTED_NOTIFICATIONS`
- [ ] 需要后台持续运行的任务才有前台服务，类型和实际工作一致

**九个条件**

- [ ] 样式是标准样式、`BigTextStyle`、`ProgressStyle`、`CallStyle`（或 `MetricStyle`）之一
- [ ] 调用了 `setRequestPromotedOngoing(true)`
- [ ] 调用了 `setOngoing(true)`
- [ ] 设了标题
- [ ] 没有任何 `setCustomContentView` / `setCustomBigContentView` / `RemoteViews`
- [ ] 不是分组摘要
- [ ] 没有 `setColorized(true)`
- [ ] 渠道重要度是 `IMPORTANCE_DEFAULT`（不是 MIN，也最好不是 LOW）

**体验**

- [ ] 同一件事从头到尾同一个通知编号
- [ ] `setOnlyAlertOnce(true)`，渠道无声无振动
- [ ] 只在状态真的变化时更新，没有每秒刷新的定时器
- [ ] 倒计时用 `setWhen` + `setUsesChronometer` + `setChronometerCountDown`，交给系统走
- [ ] 胶囊短文字少于 7 个字符
- [ ] 进度不确定时有「准备中…」之类的占位文字，不显示空白
- [ ] 结束时撤掉常驻通知，结果用普通通知
- [ ] 用户划掉后不再重发
- [ ] 小图标是单色透明的

**兼容与安全**

- [ ] 检查了 `canPostPromotedNotifications()`，不允许时只做温和提示
- [ ] 打开设置页时防住了 `ActivityNotFoundException`
- [ ] 所有 `PendingIntent` 带 `FLAG_IMMUTABLE`
- [ ] 没有任何 `miui.focus` 字段、没有悬浮窗权限
- [ ] 安卓 15 及以下模拟器上不崩溃

## 十、直接给 AI 编码代理的提示词

下面这段可以整段复制给 Claude Code 或其他 AI 编码代理。它把这篇文档的要点都写成了明确的约束，尤其是「不要做什么」，因为 AI 最容易犯的错就是自作主张「做得更好看」。

````text
我要在我的安卓 APP 里实现「安卓 16 实时更新（Live Updates）」，让一件正在进行的事显示在状态栏胶囊、锁屏和通知栏顶部；在小米澎湃 OS 3 上它会自动显示为超级岛，在三星 One UI 8 上显示在立即栏。

场景：用户点「开始复习」后，显示「复习进行中」，内容是已复习张数/总张数；用户每答完一张更新一次；用户点通知上的「结束复习」或做完最后一张时结束，结束后撤掉这条通知，改发一条普通的「复习完成」通知。

请先做这些事，再写代码：
1. 读一遍项目，告诉我现在的 compileSdk、targetSdk、minSdk、androidx.core 版本。
2. 把 compileSdk 和 targetSdk 升到 36（或以上），androidx.core 升到 1.17.0 或以上；如果升级会影响别的地方，先列出来问我。
3. 确认你用的 androidx.core 版本里 NotificationCompat.Builder 是否有 setShortCriticalText 方法；有就直接用，没有就在 Android 16（API 36）以上用 Notification.Builder.recoverBuilder(context, notification).setShortCriticalText(...) 补上。

必须遵守（缺一条系统就不会提升，而且不报错）：
- AndroidManifest 声明 android.permission.POST_NOTIFICATIONS 和 android.permission.POST_PROMOTED_NOTIFICATIONS。
- 用 NotificationCompat.Builder：setOngoing(true)、setRequestPromotedOngoing(true)、设置 contentTitle。
- 样式只能用标准样式、BigTextStyle 或 NotificationCompat.ProgressStyle（本需求用 ProgressStyle：分段 = 新词/复习/难词三段，长度为各自张数；在段落交界处打点；setStyledByProgress(true)；setProgress(已复习张数)）。
- 绝对不要用 RemoteViews / setCustomContentView / setCustomBigContentView。
- 绝对不要 setColorized(true)，不要 setGroupSummary(true)。
- 通知渠道用新的渠道 ID，重要度 IMPORTANCE_DEFAULT，在渠道上关掉声音和振动。
- 同一轮复习始终用同一个通知 ID；setOnlyAlertOnce(true)；setSilent(true)。
- 只在状态变化时更新通知，不要写每秒触发的定时器。
- 如果是限时模式，用 setWhen(结束时刻) + setUsesChronometer(true) + setChronometerCountDown(true) 让系统自己倒计时，不设 shortCriticalText。
- 胶囊短文字少于 7 个字符，例如「12/50」。
- 所有 PendingIntent 带 FLAG_IMMUTABLE；点通知回到已有的复习界面（SINGLE_TOP），不要新开重复界面。
- setDeleteIntent 记录用户划掉了；同一轮被划掉后不再重新发。
- 发通知前检查 POST_NOTIFICATIONS 权限（Android 13+）；用户拒绝也不影响复习本身。
- 用 NotificationManagerCompat.canPostPromotedNotifications() 判断用户是否允许实时更新；不允许时只在复习界面显示一行可点击的小字，点了打开 Settings.ACTION_APP_NOTIFICATION_PROMOTION_SETTINGS（带 EXTRA_APP_PACKAGE，Android 16+），捕获 ActivityNotFoundException 后退回 ACTION_APP_NOTIFICATION_SETTINGS。不要反复弹窗。
- 在 Android 16+ 上，发通知前用 Log.d("LiveUpdate", ...) 打印 notification.hasPromotableCharacteristics() 和 canPostPromotedNotifications() 的结果，方便我调试。

禁止：
- 不要使用任何小米、三星、OPPO、vivo 的私有接口或字段（例如 miui.focus.param、param_v2、focus 相关的 ContentProvider）。
- 不要用悬浮窗（SYSTEM_ALERT_WINDOW）或任何自己画的「灵动岛」。
- 不要为了保活加前台服务；这个场景不需要。
- 不要把实时更新用于提醒、推广或常驻快捷入口。

交付：
- 把所有通知相关代码放在一个文件 live/StudyLiveUpdate.kt（加一个 EndSessionReceiver），对外只暴露 ensureChannels、show、finish、canPromote、openPromotionSettings 这几个函数。
- 在代码里把「不能写 setCustomContentView / setColorized / setGroupSummary」写成注释保留，防止以后被误加。
- 告诉我你改了哪些文件、每处为什么改。
- 给我一份在小米 14（澎湃 OS 3，安卓 16）上的手动测试步骤，并告诉我怎么用 adb shell dumpsys notification --noredact 确认 flags 里有 PROMOTED_ONGOING。
````

使用建议：

- 按你的习惯，先让 AI 只做「请先做这些事」那三步并回报，你确认版本没问题之后再让它写代码。
- 如果 AI 回答「某某方法不存在」，**不要**接受它换成 RemoteViews 或悬浮窗的方案，让它回到第 2、3 步检查版本。
- AI 写完之后，把第九章的检查清单贴给它，让它逐条自查并告诉你每一条在代码的哪一行。

## 十一、常见问题

### 我能让岛上显示图片、头像、按钮吗？

公共路不行。岛上显示什么、怎么排版，是厂商决定的，你只能提供图标和几行字。按钮会出现在展开的通知里，不在岛上。如果你非常需要在岛上放图片（比如外卖 APP 放骑手头像），那是小米私有路「大岛 B 区」的能力，要走第二章那一整套申请。对个人开发者来说，不值得。

### 为什么 Claude Duet 的岛上只有字，没有进度条？

可能是因为 Claude 在云端做事，「做到百分之几」本来就算不准（写文档不是下载文件），所以只放标题、正文写当前步骤更诚实。这和官方「不确定时用占位文字，不要显示假的进度」的建议一致。你做背单词时，张数是精确的，所以可以用进度条。**有准确的进度才用进度条，没有就不用**，这本身就是一个设计判断。

### 每天晚上提醒背单词，能不能上岛？

不能，也不应该。它不是「正在进行的事」，是一个提醒。官方明确把「提醒」「还没开始的日历事件」列为不合适。用普通通知。

### 用户把我的实时更新关了怎么办？

尊重用户。你的通知会退回成普通常驻通知，功能不受影响。在复习界面放一行不起眼的说明就够了。官方说得很直接：不想要的实时更新会让用户撤销你的权限。

### 安卓 15 及以下的手机怎么办？

什么都不用额外做。`NotificationCompat` 会在旧系统上忽略不认识的设置，用户看到的是一条普通的、带进度条的常驻通知。那些手机本来就没有公共通道，强行做岛只会做出失败方式一的效果。

### 小米私有路和公共路能不能同时用？

原理上可以。小米的焦点通知本身也是建立在一条普通安卓通知上，再加一包小米专有数据，所以理论上一条通知可以同时满足实时更新的条件、又带小米字段。但两者叠加时小米优先按哪套显示，我没查到官方说明。等你哪天真的拿到小米权限，再按小米文档测试。现在不要碰。

### 我用的是 Flutter / React Native / Compose Multiplatform，也能做吗？

能，但通知这部分要写原生安卓代码（Kotlin），通过各框架的「原生模块 / 平台通道」调用。界面框架不影响通知，通知永远是安卓系统的东西。如果有现成插件，先确认它的版本是否支持 `setRequestPromotedOngoing` 和 `ProgressStyle`，很多老插件还不支持。

### 网页（比如我的个人网站）能上岛吗？

就我所知，网页发的通知没有「常驻」和「申请提升」这些选项，所以做不到。这件事只有安装在手机上的原生 APP 能做。

### 为什么 AI 编码代理默认不会这么写？

三个原因叠在一起。第一，实时更新是 2025 年安卓 16 才加的功能，`POST_PROMOTED_NOTIFICATIONS`、`setRequestPromotedOngoing`、`ProgressStyle` 这些名字在很多模型的训练资料里很少甚至没有，模型不知道有这条公共通道，就会退回它熟悉的老办法：悬浮窗、自定义布局、厂商私有接口。第二，网上关于「小米超级岛」的中文资料大多讲的是小米私有路，模型搜到的就是 `miui.focus.param`，它不会主动告诉你「这需要小米给你开权限」。第三，九个条件全是「悄悄失败」：少一条系统不报错，模型看到代码能编译、通知能发出来，就以为做好了。所以你跟 AI 协作时，**要把规范写进提示词**（第十章），并且**要求它打印调试结果**，而不是只看它说「已完成」。

### 小米以后会不会不让第三方的实时更新上岛？

有可能加条件。谷歌文档明说厂商可以加额外的资格条件，小米的超级岛产品页也写过「目前仅支持部分机型和部分应用」（这句话说的是小米私有路的覆盖范围）。你能做的就是**严格遵守官方的使用规范**：场景合规、不滥用、用户关了就不催。守规矩的 APP 被卡掉的可能性最小。

## 十二、小结

> [!tip] 记住这几点
> - **你记得没错，小米确实有一条要授权的上岛路**（焦点通知 / 超级岛服务：开发者认证、场景预审、方案审核、白名单联调、线上验证），但那是给大公司定制大岛用的。
> - **Claude Duet 最可能走的是安卓 16 的公共通道「实时更新」**：发一条满足九个条件的标准通知，系统提升它，澎湃 OS 3 自己把它画成超级岛。不用找小米，三星等厂商也接这条通道。开发者拆 ChatGPT 通知的结果（有 `PROMOTED_ONGOING`，没有任何小米字段）支持这个判断；你可以用 `dumpsys` 自己验证。
> - **丝滑的原因是 APP 什么都不画**：版面、动画、计时都是系统做的，APP 只交数据。你以前做砸，最可能是让 AI 自己画（悬浮窗、自定义视图），或者写了没有权限的小米私有字段，或者九个条件漏了一个。
> - **做法**：升版本 → 声明两个权限 → 建 DEFAULT 渠道并静音 → 标准样式 + 常驻 + 申请提升 + 标题 → ProgressStyle 显示进度或让系统走倒计时 → 同一编号更新 → 结束时撤掉换普通通知 → 旧手机自动降级。
> - **场景要守规矩**：只给「正在进行、用户发起、需要关注」的事用；提醒、推广、快捷入口都不行。

---

概念关系图：[[2026-12-13-Claude Duet为什么能上超级岛.canvas]]

## 相关

- 概念：[[实时更新]]、[[超级岛]]、[[焦点通知]]、[[状态栏胶囊]]、[[通知渠道]]、[[自定义通知视图]]、[[前台服务]]、[[厂商定制系统]]、[[优雅降级]]
- 文章：[[2026-12-13-怎么捕捉有效需求]]（在决定「给哪个场景做实时更新」时，同样要先问用户在这件事上是不是真的需要时刻关注）

## 参考资料

以下资料在 2026 年 12 月 13 日查阅。第三方资料只用作佐证，结论以官方文档为准。

- 安卓官方：Live updates（实时更新的条件、接口、胶囊规则、使用规范）：https://developer.android.com/develop/ui/views/notifications/live-update
- 安卓官方：Create a progress-centric notification（ProgressStyle）：https://developer.android.com/develop/ui/views/notifications/progress-centric
- 安卓官方：Android 16 进度型通知：https://developer.android.com/about/versions/16/features/progress-centric-notifications
- 安卓官方：API 36 中 Notification 的变化：https://developer.android.com/sdk/api_diff/36/changes/android.app.Notification
- 安卓官方：API 36 中 Notification.Builder 的变化：https://developer.android.com/sdk/api_diff/36/changes/android.app.Notification.Builder
- 安卓官方：API 36.1 中 Notification.Builder 的变化：https://developer.android.com/sdk/api_diff/36.1/changes/android.app.Notification.Builder
- 安卓官方：androidx.core 版本说明：https://developer.android.com/jetpack/androidx/releases/core
- 小米澎湃 OS 开发者平台：焦点通知是什么：https://dev.mi.com/xiaomihyperos/documentation/detail?pId=2146
- 小米澎湃 OS 开发者平台：超级岛开发指南：https://dev.mi.com/xiaomihyperos/documentation/detail?pId=2131
- 小米澎湃 OS 开发者平台：超级岛接入流程：https://dev.mi.com/xiaomihyperos/documentation/detail?pId=2132
- 开发者议题：关于小米灵动岛：可以用 Android 16 原生 Live Updates 实现（拆解 ChatGPT 通知）：https://github.com/HFDLYS/BJTUselfService/issues/43
- 开发者议题：上岛！（小米私有路的接入要点与渠道重要度的坑）：https://github.com/ccch1mneyyy/dsh-Go/issues/139
- 第三方调研：HyperOS 超级岛能力调研：https://github.com/Makia9879/ElectricWave/blob/master/docs/research/hyperos-dynamic-island-capability.md
- Android Authority：One UI 8 将让第三方 APP 通过实时更新进入立即栏（2025 年 7 月）：https://www.androidauthority.com/one-ui-8-live-updates-support-3573794
- SamMobile：One UI 8 立即栏整合安卓 16 实时更新（2025 年 5 月）：https://www.sammobile.com/news/one-ui-8-now-bar-integrates-android-16-live-updates/
