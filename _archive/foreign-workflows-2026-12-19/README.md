# 归档：不属于 FollowDeck 的 GitHub Actions 工作流（2026-12-19）

`followdeck-ios` 仓库历史上被共用，远端 main 里陆续混进别的项目的 workflow（Dark Room / Glass Aviary /
Drowned Bell / Waterworks 等游戏，以及 `Compile Errors: Field Notes`，ASC App ID 6845480602，
bundle `com.lixing.compileerrors`）。它们和 FollowDeck（ASC 6838357401，bundle `com.lixing.followdeck`）
无关，但会出现在本仓的 Actions 列表里、在每次 rebase 时制造冲突，也会让"哪个工作流属于哪个产品"变得不可判。

处理方式：**移动归档，不是删除**。文件内容原样保留在本目录，只是离开了 `.github/workflows`，
因此不会注册成 Actions 工作流、不会被执行，也不会再随主线变更冲突。

保留在 `.github/workflows` 的只有三个属于 FollowDeck 的工作流：

- `ci.yml` —— iOS / visionOS 构建、签名、上传、ASC 操作（含 SDK 27 闸门与隐私清单入包断言）
- `shots.yml` —— iOS 商店截图
- `shots-visionos.yml` —— visionOS 商店截图

## 恢复某个工作流

```bash
# 单个恢复（在仓库根目录执行）
git mv _archive/foreign-workflows-2026-12-19/<file>.yml .github/workflows/<file>.yml
git commit -m "restore: <file>"
git push
```

若对应项目需要长期使用这些工作流，正确做法是把它们迁回该产品自己的仓库，而不是继续放在 FollowDeck 仓库里。

## 归档清单（65 个）

- asc-avail / asc-beta-fill / asc-copyright / asc-diag / asc-doctor / asc-final / asc-finish / asc-fix /
  asc-info / asc-internal / asc-listing / asc-meta / asc-price / asc-reveal / asc-reveal2 /
  asc-review-retry / asc-review-submit / asc-shots-fix / asc-state / asc-status / asc-store-submit /
  asc-submit-now / asc-testflight / asc-verify（均指向 App 6845480602）
- darkroom / deadmound / drownedbell / gildedmeridian / glassaviary / glassorchard / lamplight /
  lowtide（2）/ midnightdeck / ninthgate / paneroom / saltmosaic / sandpeople / silverreel /
  unreadable / vermiliontide / waterworks-ios-archive（hiddenones 系列游戏）
- drift-age / drift-attach / drift-beta / drift-check2 / drift-check3 / drift-meta / drift-meta2 /
  drift-read / drift-release / drift-shots / drift-submit / drift-submit2 / drift-submit3 /
  drift-tester-read（compileerrors 相关）
- fn-fix / fn-reattach / fn-reject-read / fn-resubmit / fn-resubmit2 / fn-resubmit3 / fn-resubmit4
- game-release / hidden-upload
