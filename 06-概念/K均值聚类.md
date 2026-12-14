---
类型: 概念
涉及方向:
  - AI
---

# K均值聚类

> [!summary] 一句话
> 先定好分成 K 群，放 K 个中心，让每个点归到最近的中心，再把中心挪到各群正中间，反复几轮直到稳定。英文叫 K-means。

## 例子

把顾客按消费金额和频率分成三档，K-means 很快很好用；但让它分一个圆环形状的数据，它会把圆环切成几块扇形。

## 容易混淆的

- 和 [[DBSCAN]] 的区别：K-means 假设每个群是围着一个中心的圆团，离群点也会被硬塞进某个群；DBSCAN 按密度找群，离群点单独留出来。

## 用到它的文章

```dataview
TABLE WITHOUT ID file.link AS 文章, 方向, 日期
FROM "01-AI" OR "02-软件工程" OR "03-产品与商业" OR "04-人生思考" OR "05-职业规划"
WHERE 方向 AND contains(概念, this.file.link)
SORT 日期 DESC
```
