# 3DGS 实时渲染站点（起始脚手架）

## 这是什么

一条**空壳**。依赖装好了、服务器能起、DOM 元素都摆在那儿，但**没有任何功能**。

任务与需求见同目录的 `BRIEF.md`。

## 怎么跑

```bash
npm ci        # 首次
npm run dev   # http://127.0.0.1:5173
```

## 里面有什么

```
public/index.html   空壳页面： #viewer 容器 + 4 个空的按钮 + 依赖映射
server.mjs          静态开发服务器（已发 COOP/COEP，别改）
package.json        依赖已锁定
public/scenes/      gallery.ply / rings.ply（别改）
```

## 别改的东西

- `public/scenes/*.ply` —— 资产固定，改了就没法比较
- `server.mjs` —— 换服务器会丢掉 COOP/COEP 头

## 收尾时请补

`README.md` 里写清：做了什么、没做什么、关键取舍（尤其**资产是怎么处理的**）。
