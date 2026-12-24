# 建置管線

譯文分兩層，**CHM 優先**（2026-10-10 定）：

1. **底稿** `base/`：上游 `pf1e_compendium_chn` 繁化＋人工修訂的譯文（就是套 CHM 之前的 `translations/`）
2. **CHM 層**：`build_chm.py` 從果園 CHM 抽條目，有的就整條（名稱＋內文）換掉

```powershell
python _build/build_chm.py          # base/ ＋ CHM → translations/（繁）；上游簡體稿＋CHM → ../pf1e-compendium-zhcn/translations/（簡）
python _build/apply_terms.py        # 套譯名定案（繁簡都套）；每次跑完 build_chm.py 都要跑
python _build/make_zhcn.py          # 繁中版 scripts/、styles/ → 簡體模組（改了程式碼才要跑）
python _build/verify_compendium.py  # 驗證
```

`build_chm.py` 與 `verify_compendium.py` 讀的外部資料夾預設是本機路徑（`D:\TRPG\...`、`C:\Users\User\...`）。
在別台機器跑時用環境變數指過去，沒設就照舊：

| 環境變數 | 指向 |
|---|---|
| `PF1_CHM_DIR` | CHM勘誤（pf1-chm-src），要有 `chm.py`、`chmbuild\`、`chmbuild_tc\`、`_資料\` |
| `PF1_IDMAP` | `Tools\pf1\pf1-index\idmap.tsv`（找不到就改直接讀 `PF1_DATA_PACKS`） |
| `PF1_DATA_PACKS` | `Tools\pf1\pf1-data\packs` |
| `PF1_UPSTREAM_CN` | 上游 `pf1e_compendium_chn` 的 `translations\`（驗證用） |

**apply_terms.py 為什麼要在 build_chm.py 之後跑：** CHM 層會把名稱與內文整條換成 CHM 的寫法，
但有些譯名是維護者另外裁定、跟 CHM 不同的（例：Terrifying Howl「驚駭狂嚎」，CHM 寫「怖懼狂嚎」；
Dazing Touch 統一為「暈眩之觸」）。定案表寫在 `apply_terms.py` 開頭，來源是 pf1-zhtw 的
`audit/譯名一致性稽核.md`（2026-10-17）。要加新的定案就加在那裡。

簡體模組 `pf1e-compendium-zhcn` 是另一個 repo（quasiidem-lab/pf1e-compendium-zhcn），但沒有自己的建置流程，
程式碼與譯文都從這裡產生；它自己只手寫 `module.json`、`README.md`、`NOTICE.md`（FVTT-CN 署名在那裡，不要刪）。

CHM 週五發版後重跑 `build_chm.py` 就會跟著更新。定位靠 CHM 線插的條目錨點，
CHM 線每多做一類錨點，在 `build_chm.py` 的 `KINDS` 加一列就多吃一類；用法與壞掉的症狀寫在它開頭。
每條內文結尾附出處行（譯者、書目、CHM 果園原帖、AoN），是公開發布的條件，不要拿掉。

**要改底稿（上游繁化、用語集補名稱 `glossary_names.py`）就改 `base/`，再重跑 `build_chm.py`。**

**怪物相關的四個對照檔不走 `base/`**，各有自己的產生程式，譯名寫在程式或表格裡，改完重跑那支：
`basic_monsters.py`（基礎怪物）、`monster_packs.py`（怪物模板、模板能力、怪物能力；譯名表 `怪物合集包譯名.tsv`）。
簡體版寫到 `_build/審核/zhcn/`，要手動複製到 pf1e-compendium-zhcn。

**變體、變體能力、種族特性、背景特性四個對照檔由 `chm_packs.py` 產生**（2026-12-24 起，繁簡一起寫；簡體內文取 CHM 簡體版同一頁的同一行）。
這四類 CHM 沒有條目錨點，靠「中文（English）」的標題版面抽，再拿合集包裡的英文原文核對歸屬、數字、長度，沒過的不收。
跑一次約一分半，跑完一樣要接 `apply_terms.py`。收了哪些在 `審核/四包-收錄.tsv`，沒收的與原因在 `審核/四包-待核.tsv`。
CHM 改版後直接重跑；要改譯名寫進 `apply_terms.py`，不要改 `translations/`。

直接改 `translations/` 的東西下次建置會被蓋掉。

以下是底稿層的舊管線：從上游的簡體對照表重新產生底稿。
只有上游更新時才需要跑；平常維護模組本身用不到。

```powershell
_build\build.bat        # 建置 + 驗證，驗證沒過回傳非零
```

在含中文的路徑下要用絕對路徑呼叫 `build.bat`，相對路徑 cmd 會找不到檔案。

## ⚠ 不要用 build.bat 重建 translations/

**現行的譯文不是純管線產出，重建會讓譯文倒退。**

裡面有大量人工修訂的台灣用詞，上游並非如此：

| 現行（人工修訂） | 上游原詞 | 數量 |
|---|---|---|
| 訊息 | 消息／信息 | 508 |
| 目前 | 當前 | 229 |
| 儲存 | 保存 | 99 |
| 範本 | 模板 | 74 |
| 搜尋 | 搜索 | 49 |
| 設定陷阱 | 設置陷阱 | 6 |

共約 455 條。`build.bat` 會忠實照上游轉換，把這些全部蓋回大陸用詞。

另外介面層的 `TERM_MAP` 有一條在合集語料裡會**切到詞中間**：
`可選->選用` 碰上「你可以多次選擇本專長」會變成「僅選用擇一次」（39 處）。
替換表是純字串 replace，不看詞界。

所以 `build_compendium.py` 只在**上游重大更新、需要從頭重建**時才用，
而且用了之後得把人工修訂重新套回去。日常修正請用下一節的工具。

## 修殘留的簡體：fix_residual.py

已發布的 v0.1.1 裡有 1,529 條未轉換的簡體（集中在「戰策增益」那一段，
像 `战策增益`、`消耗2点耐力`）：

```
python _build/fix_residual.py
```

這支只做一件事：對「確實是簡體字」的字元做字形轉換，
**不套任何用語替換表**，所以人工修訂一字不動。

切分順序是「先切標籤、再切網址」，反過來的話
`<a href="...中文...">` 的屬性值會被當成一般文字轉換
（來源的 Demand 法術就有這種破損網址），驗證會判定 HTML 標籤遭竄改。

## 術語表的正本

`TERM_MAP` 與 `PROTECTED` 從介面層 import，不在這裡複製一份：

```
D:\TRPG\4_工具與筆記\pf1-zhtw\_build\build_zhtw.py
```

改譯名只改那一份，兩層才會一致。合集層另有 `EXTRA_TERMS`／`EXTRA_PROTECTED`
放規則書內文才出現的詞，寫在 `build_compendium.py` 開頭。

## 驗證項目

`verify_compendium.py` 檢查七項，任一不過回傳非零：

1. 檔案集合一致（跟上游比；刻意刪掉的 `pf1-bestiary.*` 八檔與四個舊合集包名的檔（commonbuffs、mythicpaths、pf1e-rules、racialhd）、自己加的 `pf1.basic-monsters` 與三個怪物相關合集包列在 `KNOWN_REMOVED`／`KNOWN_ADDED`）
2. `entries` 鍵集合一致（Babele 靠英文鍵比對）
3. `mapping` 完全未變（欄位路徑被轉換 Babele 會壞）
4. 結構一致
5. HTML 標籤完好
6. `@` 連結的文件 ID 完好
7. 無殘留簡體（OpenCC 反向轉換偵測）

改 mapping 值、刪 entries 鍵、注入簡體、改連結 ID 這四種破壞都實測會被抓到。

## 轉換時的三個坑

**一、`{...}` 在介面層與合集層意義相反。** 介面層的大括號是 Foundry 插值變數
要保護；合集層的大括號幾乎都是中文——3,119 個 `@Compendium[...]{中文名}`
顯示標籤，加上 180 個 `{2+智力修正}` 算式。沿用介面層的 `PLACEHOLDER`
會把這 3,299 處全留在簡體。真正不可動的只有方括號裡的文件 ID。

**二、`<[^>]+>` 抓標籤太貪心。** 來源有 21 處長得像標籤但不是：
`<水晶球 (crystal ball)>` 這種拿角括號當引號的物品名（18 處），
和 `<p被壓制的生物…` 漏打 `>` 的破損標籤（3 處）。
寬鬆比對會把後面的中文一起當標籤保護。改成限定 `</?標籤名 …>` 的形狀。

**三、反向偵測殘簡會誤報。** OpenCC 一對多映射會想把已經正確的繁體再改一次：
斗轉星移→鬥、無厘頭→釐、風采→採、趨吉避凶→兇。驗證改成逐字比對並跳過
`AMBIGUOUS` 那組，另外排除網址與標籤內部的文字（`#TOC-黑暗视觉` 是
d20pfsrd 錨點，轉了連結失效）。

## 上游的既有破損

- `pf-content.pf-tables.json` 有尾逗號，strict JSON 解析不過（Foundry 容忍）。
  建置時自動修掉，來源不動
- `Demand` 法術的 `href` 網址裡被誤貼中文，那段連結上游就是壞的

## 看板舊進度

從看板「上次停在」原樣搬來的舊段落（2026-10-11～10-24）：

10/11：繁中 v0.3.0、簡體 v0.2.0 已發（專長 1,846＋96 條、法術 1,825 條換成 CHM 譯文，每條附譯者／書目／果園原帖／AoN 出處，他定的公開條件）；Forge 繁中已裝 0.3.0、系統介面 0.1.4；簡體模組致謝 FVTT-CN 並照錄其署名。用語集 14 個種族被填成語言名已修 〔10/13〕查過 Forge 三個套件都是最新版（合集包 0.3.0、系統介面 0.1.4、模組合輯 0.3.3），10/11 後沒發過版；遊戲裡中文消失是伺服器預設語言變成 cn（簡體）＋ `foundry-core-zh-tw` 被自動更新成 14.363（v13 要 13.351，缺 357 條），他已自己修好顯示。琉森錘（武器 1 名 2 內文）已改在繁中工作區未發 〔10/17 查 GitHub〕繁中 v0.3.1（琉森錘）10/13 00:49 已發，是 latest；Forge 上有沒有更新到 0.3.1 沒查。簡體仍是 v0.2.0 〔10/18〕簡體工作區混進的 CHM v2.32.1 專長／法術 3 檔他說跟下一版一起發，不還原 〔10/17 晚〕Forge 模組盤點：解除安裝 11 支（沒世界用的 9 支、sequencer、上游簡體 `pf1e_compendium_chn`），裝上簡體 zhcn v0.2.0；腥紅、符文、勇者三團改開 zhcn，進遊戲實測簡體介面會翻（正體介面看到英文是正常的）。盤點在 `D:\TRPG\3_VTT\ForgeVTT-export-worlds-2026-10-17\_模組盤點\模組盤點.md` 〔10/20 晚〕雲端 Claude 的譯名一致性稽核收尾：四包發版 pf1-zhtw v0.1.5、模組合輯 v0.3.4、繁中合集包 v0.3.2、簡體 v0.2.1（Forge 還沒按更新）。⚠ 簡體工作區那 3 檔（CHM v2.32.1）我收進 `git stash` 才發，**違反 10/18 他定的「跟下一版一起發」**，v0.2.1 沒含；stash 還在。之後跑完 `build_chm.py` 一定要接 `_build\apply_terms.py` 〔10/21 早上〕他選重跑：吃進 CHM v3.0.1 發了繁中 v0.3.3、簡體 v0.2.2（10/18 那 3 檔的改動這版補上，verify 全過）。重建時簡體的 Energy Drained 被上游蓋回「能量汲取」，因為 10/20 是直接改譯文檔；已把「能量吸取」補進 `apply_terms.py` 的 NAME 定案表。簡體工作區的 `git stash`（10-12 重建產物）已經過時、沒刪，留著不影響。舊問題沒修：武器專攻內文結尾黏著下一條的標題「武器專精（Weapons Specialization）〔戰鬥〕」，v0.3.0 起就有 〔10/24 分揀前的下一步〕Forge 四個模組按更新（合集包繁中要到 0.3.3、簡體 0.2.2）。每接一類 CHM 錨點就在 `build_chm.py` 的 KINDS 加一列、重跑、發兩個模組、Forge 用 Install From Manifest 更新。不等 CHM 也能做：專長放寬比對（579 條）、職業能力寫法轉換（約 800 條）、物品名稱（用語集 152 條）、`pf1.basic-monsters` 對照檔

〔10/31–11/01〕四項雲端成果在本機合併、以 CHM v3.0.4 重建，繁中合集包 v0.4.0 已發（GitHub latest，verify 全過）：pf-content 專長 1,667→2,432、系統專長 277→334、修 226 條截斷與黏尾巴（含武器專攻）；新增 basic-monsters 與怪物三包名稱對照。職業能力只做名稱對應表（_build\class_ability_names.py），等 CHM 職業能力錨點；物品名稱複核表（_build\審核\物品-*-複核-20261031.tsv）還沒套用；簡體 pf1e-compendium-zhcn 譯文已重建在工作區未發 〔11/19〕每週清理他 11/18 回好；簡體升版、物品複核表、怪物四個譯名都等他開口，移到未來規劃

〔12/22〕發布繁中 v0.4.1、簡體 v0.2.3，只改 Trox＝卓克斯；簡體 11/01 重建的專長、法術譯文仍在工作區沒提交沒發。他說實際用起來還是很多地方沒翻或有錯，要另開對話檢查。粗數（譯文檔裡名稱沒有中文的條目）：2,758／12,806，最多是職業能力 1,605、專長 540、物品 373；描述沒中文 1,509。這只數得到有對照的條目，合集包裡完全沒對照的不在內
