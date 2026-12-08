# 前端串接說明（給前端組員）

> 後端負責人整理，2026-11-04。有任何問題、API 回傳怪怪的，直接找後端。

---

## 1. 先看這裡（30 秒版）

- **API 網址**：`https://ubuntu-01.tailbb5366.ts.net/api/v1`
- **互動式文件**（可以直接在網頁上按「Try it out」試打）：<https://ubuntu-01.tailbb5366.ts.net/docs>
- 任何網路都連得到（學校、家裡、手機 4G），有 HTTPS
- **CORS 已開放所有來源**：你在 `localhost` 開發、或部署到 GitHub Pages／Vercel／Netlify，都可以直接 `fetch`
- 全部都是 **GET**、不用登入、不用 API key
- 資料：113 位第 11 屆立委，其中 72 位有台股持股；股價每個交易日自動更新

---

## 2. API 一覽

所有網址前面都要加 `https://ubuntu-01.tailbb5366.ts.net/api/v1`。

| 網址 | 用途 | 適合的頁面 |
|---|---|---|
| `GET /meta` | 資料更新日期、立委人數 | 頁尾「資料更新於…」 |
| `GET /politicians` | 立委列表（預設依市值由高到低） | 首頁排行榜 |
| `GET /politicians/{id}` | 單一立委 + 持股明細 | 立委個人頁 |
| `GET /politicians/{id}/changes` | 最近兩次申報的持股變化 | 立委個人頁（選做） |
| `GET /stocks` | 立委持有的股票（預設依持有人數） | 「立委最愛股票」頁 |
| `GET /stocks/{code}` | 單一股票 + 哪些立委持有 | 個股頁 |

### 2.1 `GET /meta`

```json
{
  "latest_price_date": "2026-11-04",
  "latest_declared_date": "2026-06-29",
  "last_crawled_at": "2026-11-04T10:30:21.588143",
  "politician_count": 113
}
```

| 欄位 | 說明 |
|---|---|
| `latest_price_date` | 資料庫裡最新的股價日期 |
| `latest_declared_date` | 最新一份申報的日期 |
| `last_crawled_at` | 爬蟲最後成功的時間（**UTC**，台灣時間要 +8 小時） |
| `politician_count` | 立委人數 |

### 2.2 `GET /politicians`

**參數（都可以不給）**

| 參數 | 預設 | 可用值 | 說明 |
|---|---|---|---|
| `sort` | `-market_value` | `-market_value`、`market_value`、`name`、`-name` | `-` 開頭代表由大到小 |
| `party` | 全部 | `中國國民黨`、`民主進步黨`、`台灣民眾黨`、`無黨籍` | 要**完全相同**的字串 |
| `limit` | `20` | 1～100 | 一頁幾筆，**最多 100** |
| `page` | `1` | 1 以上 | 第幾頁 |

例：`/politicians?party=民主進步黨&sort=-market_value&limit=10`

```json
{
  "items": [
    {
      "id": 110107,
      "name": "顏寬恒",
      "name_alt": null,
      "photo_url": "https://www.ly.gov.tw/Images/Legislators/110107.jpg",
      "party": "中國國民黨",
      "session": "第11屆",
      "declared_date": "2025-11-01",
      "market_value": 359786244.75,
      "missing_price": false
    }
  ],
  "total": 113,
  "page": 1,
  "limit": 20
}
```

| 欄位 | 說明 |
|---|---|
| `id` | 立委編號，個人頁用這個 |
| `name_alt` | 族語名／羅馬拼音，目前都是 `null`，可以先不顯示 |
| `photo_url` | 立法院官網的照片，可以直接放 `<img>` |
| `declared_date` | 申報日。沒有申報資料時是 `null` |
| `market_value` | 持股估算市值（新臺幣元）。**沒有台股持股時是 `null`**（目前 41 位） |
| `missing_price` | `true` 代表有持股查不到股價，市值會偏低（目前都是 `false`，但請處理） |
| `total` | 符合條件的總筆數，拿來算總頁數 |

> 排序時，`market_value` 是 `null` 的立委**一律排在最後**（不論由大到小或由小到大）。

### 2.3 `GET /politicians/{id}`

例：`/politicians/110010`

```json
{
  "id": 110010,
  "name": "何欣純",
  "name_alt": null,
  "photo_url": "https://www.ly.gov.tw/Images/Legislators/110010.jpg",
  "party": "民主進步黨",
  "session": "第11屆",
  "declared_date": "2025-11-01",
  "market_value": 821700.0,
  "missing_price": false,
  "district": "臺中市第7選舉區",
  "price_date": "2026-11-03",
  "holdings": [
    {
      "stock_code": "2008",
      "stock_name": "高興昌",
      "owner": "配偶",
      "shares": 16000,
      "close": 30.8,
      "market_value": 492800.0
    }
  ]
}
```

| 欄位 | 說明 |
|---|---|
| `district` | 選區。**不分區立委是 `null`**，請顯示「不分區」 |
| `price_date` | 這位立委的市值是用哪一天的股價算的 |
| `holdings` | 持股清單。沒有持股時是空陣列 `[]` |
| `holdings[].owner` | `本人`、`配偶`、`未成年子女` 三種 |
| `holdings[].shares` | 股數（1 張 = 1,000 股） |
| `holdings[].close` | 收盤價；查不到股價時是 `null` |
| `holdings[].market_value` | 這一檔的市值 = `shares × close`；查不到股價時是 `null` |

### 2.4 `GET /stocks`

只會列出**有立委持有**的股票（目前 415 檔），不是全部台股。

| 參數 | 預設 | 可用值 |
|---|---|---|
| `sort` | `-holders` | `-holders`（持有人數多→少）、`holders`、`code`（代號） |
| `limit` / `page` | 20 / 1 | 同上，`limit` 最多 100 |

```json
{
  "items": [
    {
      "code": "2330",
      "name": "台積電",
      "market": "TWSE",
      "holders": 20,
      "close": 2295.0,
      "price_date": "2026-11-03"
    }
  ],
  "total": 415,
  "page": 1,
  "limit": 20
}
```

| 欄位 | 說明 |
|---|---|
| `market` | `TWSE` 上市、`TPEx` 上櫃、`ESB` 興櫃 |
| `holders` | 幾位立委持有 |
| `close` | 最新收盤價（興櫃是當天最新成交價） |

### 2.5 `GET /stocks/{code}`

例：`/stocks/2330`。`holders` 依股數由多到少排好了。

```json
{
  "code": "2330",
  "name": "台積電",
  "market": "TWSE",
  "close": 2295.0,
  "price_date": "2026-11-03",
  "holders": [
    {
      "politician_id": 110113,
      "name": "蘇清泉",
      "party": "中國國民黨",
      "owner": "配偶",
      "shares": 17000,
      "market_value": 39015000.0
    }
  ]
}
```

`holders[].politician_id` 可以連到立委個人頁。

### 2.6 `GET /politicians/{id}/changes`（選做）

最近兩次申報的持股變化，例：`/politicians/110096/changes`。目前只有 **17 位**有前一次申報可以比較。

```json
{
  "id": 110096,
  "name": "鄭天財Sra Kacaw",
  "current_date": "2025-11-01",
  "previous_date": "2024-11-01",
  "changes": [
    {
      "stock_code": "2887",
      "stock_name": "台新新光金",
      "owner": "配偶",
      "status": "新增",
      "previous_shares": 0,
      "current_shares": 10080,
      "diff": 10080,
      "note": "可能來自 2025-07-24 新光金合併換股，不一定是買進"
    }
  ]
}
```

| 欄位 | 說明 |
|---|---|
| `previous_date` | **`null` 代表沒有前一次資料**，請顯示「尚無前次申報可比較」，不要顯示「沒有變化」 |
| `changes` | 依變動股數由多到少。有 `previous_date` 但這裡是 `[]`，才是真的沒有變化 |
| `status` | `新增`、`增加`、`減少`、`出清` |
| `note` | 多半是 `null`；有文字時請一起顯示 |

> 畫面請照用這四個詞，**不要寫成「買進／賣出」**：配股、分割、合併換股、贈與也會讓股數改變。

### 2.7 錯誤格式

錯誤一律長這樣，用 HTTP 狀態碼判斷，`message` 可以直接顯示給使用者：

```json
{ "error": { "code": "not_found", "message": "找不到這位立委" } }
```

| 狀態碼 | `code` | 什麼時候 |
|---|---|---|
| 404 | `not_found` | 立委 id 或股票代號不存在 |
| 422 | `validation_error` | 參數不對，例如 `limit=500`、`sort=abc`（會多一個 `details` 說明哪裡錯） |
| 500 | `internal_error` | 後端出錯，請通知後端 |

---

## 3. ⚠️ 一定會踩到的坑

1. **`market_value` 可能是 `null`**：113 位裡有 41 位沒有台股持股（沒申報股票，或只有外國／未上市股票）。請顯示「無台股持股」之類的文字，**不要顯示成 0 或 NaN**。
2. **`limit` 最多 100，但立委有 113 位**：要顯示全部的話，抓 `page=1` 和 `page=2` 再合併（`limit=100`）。
3. **API 沒有姓名搜尋**：搜尋框請在前端做——抓全部 113 位（上面第 2 點）後，用 `name.includes(關鍵字)` 過濾。
4. **同一檔股票可能出現兩列**：同一個人有一般持有和信託持有時，會有兩筆相同的 `stock_code`。React／Vue 列表的 `key` **不要只用 `stock_code`**，可以用 `` `${stock_code}-${owner}-${index}` ``。
5. **政黨篩選要完全相同的字串**：例如 `台灣民眾黨`，不是 `民眾黨`。網址裡有中文時，用 `URLSearchParams` 或 `encodeURIComponent` 處理。
6. **不分區立委 `district` 是 `null`**，請顯示「不分區」。
7. **數字格式化**：市值是「元」，數字很大。建議顯示成「3.60 億」「82.2 萬」，或用 `toLocaleString('zh-TW')` 加千分位。
8. **伺服器偶爾會連不到**（例如停電、維修）：`fetch` 失敗時請顯示「資料暫時無法載入」，不要整個頁面壞掉。

---

## 4. 程式範例

### 4.1 API 網址放在一個地方

**不要**在每個檔案寫死網址，之後換網址只要改一個地方。用 Vite 的話：

`.env`

```
VITE_API_BASE=https://ubuntu-01.tailbb5366.ts.net/api/v1
```

`src/api.js`

```js
const BASE = import.meta.env.VITE_API_BASE;

async function get(path, params = {}) {
  const qs = new URLSearchParams(params).toString();   // 會自動處理中文
  const res = await fetch(`${BASE}${path}${qs ? `?${qs}` : ''}`);
  const data = await res.json();
  if (!res.ok) throw new Error(data.error?.message ?? '資料暫時無法載入');
  return data;
}

export const getMeta = () => get('/meta');
export const getPoliticians = (params) => get('/politicians', params);
export const getPolitician = (id) => get(`/politicians/${id}`);
export const getStocks = (params) => get('/stocks', params);
export const getStock = (code) => get(`/stocks/${code}`);

// 抓全部立委（113 位要兩頁）
export async function getAllPoliticians(params = {}) {
  const first = await getPoliticians({ ...params, limit: 100, page: 1 });
  const pages = Math.ceil(first.total / 100);
  const rest = await Promise.all(
    Array.from({ length: pages - 1 }, (_, i) => getPoliticians({ ...params, limit: 100, page: i + 2 })),
  );
  return [first, ...rest].flatMap((p) => p.items);
}
```

> 不是用 Vite 的話，概念一樣：把網址放在一個設定檔，其他地方 import。

### 4.2 金額顯示

```js
export function formatMoney(value) {
  if (value == null) return '無台股持股';
  if (value >= 1e8) return `${(value / 1e8).toFixed(2)} 億`;
  if (value >= 1e4) return `${(value / 1e4).toFixed(1)} 萬`;
  return `${Math.round(value).toLocaleString('zh-TW')} 元`;
}
```

### 4.3 最簡單的測試

不用寫程式，直接在瀏覽器網址列貼上就能看到資料：

```
https://ubuntu-01.tailbb5366.ts.net/api/v1/politicians?limit=5
```

---

## 5. 你們需要做的事

### 必做

- [ ] **把 API 網址放進設定檔**（第 4.1 節），不要寫死在各個元件裡
- [ ] **首頁：市值排行榜**——`GET /politicians`，顯示照片、姓名、政黨、市值；可依政黨篩選、分頁
- [ ] **立委個人頁**——`GET /politicians/{id}`，顯示基本資料和持股表格（股票、所有人、股數、收盤價、市值）
- [ ] **個股頁**——`GET /stocks/{code}`，顯示哪些立委持有，點名字可以連到個人頁
- [ ] **「立委最常持有的股票」頁**——`GET /stocks?sort=-holders`
- [ ] **處理第 3 節的坑**，特別是 `null` 市值和連線失敗
- [ ] **每一頁都顯示兩個日期**：「申報日 2025-11-01」和「股價日 2026-11-03」。市值是用「申報時的股數 × 最新股價」估算的，兩個日期都要讓人看到，才不會誤導
- [ ] **免責聲明**（放頁尾），可以直接用：

  > 本站持股資料來自監察院公職人員財產申報公報，股價來自臺灣證券交易所、證券櫃檯買賣中心。市值為「申報股數 × 最新收盤價」之估算，不含外國股票及未上市股票，申報日之後的買賣無法反映。本站為課堂專題，僅供參考。

- [ ] **部署成公開網站**（GitHub Pages、Vercel、Netlify 都可以，免費），部署好**把網址告訴後端**

### 選做（加分）

- [ ] 姓名搜尋框（第 3 節第 3 點）
- [ ] 政黨統計圖（各黨有持股人數、市值分布）。注意合計市值會被少數人拉高，建議同時呈現「有持股比例」或中位數
- [ ] 手機版排版（老師、同學很可能用手機看）
- [ ] 持股表格可以依市值排序

---

## 6. 常見問題

**Q：API 打不開怎麼辦？**
先用瀏覽器開 <https://ubuntu-01.tailbb5366.ts.net/api/v1/meta>。打不開的話可能是伺服器關機了，請通知後端。

**Q：為什麼某位立委的市值是 null？**
他沒有申報台股（申報表上寫「本欄空白」），或只有外國股票、未上市股票，這些沒有台股股價，算不出市值。

**Q：資料多久更新一次？**
股價：每個交易日傍晚自動更新（偶爾會晚一天，證交所更新比較慢）。持股：一年一次，監察院公布新的申報後，後端會手動更新。

**Q：可以叫 API 一次給我全部資料嗎？**
`limit` 最多 100，用第 4.1 節的 `getAllPoliticians()` 就好。資料量很小，不會慢。

**Q：需要新的 API 或欄位？**
直接跟後端說要做什麼畫面、需要哪些資料，後端來加。
