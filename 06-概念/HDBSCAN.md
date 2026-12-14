---
类型: 概念
涉及方向:
  - AI
---

# HDBSCAN

> [!summary] 一句话
> DBSCAN 的升级版：不固定一个半径，而是看在所有半径下哪些群最稳定、存在得最久，挑这些群作为结果，所以疏密不一的群也能同时认出来。

## 例子

一个热门商品有上千条链接、一个冷门商品只有五六条，DBSCAN 很难用一个半径同时照顾；HDBSCAN 能把两者都认成群，并给每个点一个「有多离群」的分数。

## 容易混淆的

- 和 [[DBSCAN]] 的区别：主要参数从「半径 ε」变成更直观的「最小群大小」；多了离群分数，方便排序「先看哪些」。理解上比 DBSCAN 多一层。

## 用到它的文章

```dataview
TABLE WITHOUT ID file.link AS 文章, 方向, 日期
FROM "01-AI" OR "02-软件工程" OR "03-产品与商业" OR "04-人生思考" OR "05-职业规划"
WHERE 方向 AND contains(概念, this.file.link)
SORT 日期 DESC
```
