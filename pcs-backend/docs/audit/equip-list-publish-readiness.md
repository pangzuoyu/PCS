# 设备一览表发布就绪度盘点（批 2 · Task 1 · `TODO-311` 前置）

> ⚠️ **本文件由脚本生成** ⇒ ⇒ ⇒ 复跑命令见下 ⇒ ⇒ ⇒ 手工改动会被覆盖。

**为什么有这份清单**：批 2 裁决 A1 给发布加**四类边界硬阻断**（严闸）
⇒ ⇒ ⇒ 严闸会拦下现有用法 ⇒ ⇒ ⇒ 裁决要求「先跑存量口径比对 ⇒ 把『本来就不该发的』
**显式登记** ⇒ **不许偷偷放宽闸**」⇒ ⇒ ⇒ 这份清单就是那次比对。

**口径与闸同源**：判据取自 `pcs-backend/app/services/equip_list/publish_readiness.py`
⇒ ⇒ ⇒ 闸（`publish.py`）与盘点脚本**逐字一致** ⇒ ⇒ ⇒ 「清单说干净、闸拦下」不可能发生。

**复跑**：

```bash
cd pcs-backend
uv run python scripts/audit_equip_list_publish_readiness.py --database pcs \
    --out docs/audit/equip-list-publish-readiness.md
uv run python scripts/audit_equip_list_publish_readiness.py --database pcs_test \
    --out docs/audit/equip-list-publish-readiness.md
```

⚠️ **一库一进程**（`--database` 只给库名 ⇒ 口令从 `.env` 读 ⇒ 不进命令行）。

**「处置」不在本文件里** —— 本文件是**机器产出**（随时可重生成）⇒ ⇒ ⇒
人核结论写在**手维护**的 [`equip-list-publish-readiness-verdicts.md`](./equip-list-publish-readiness-verdicts.md) ⇒ ⇒ ⇒ 复跑不会冲掉人核。

**「处置」的填法**（人核后逐条写）：`修数据` / `登记为已知阻塞` / `该项目不发布`
⇒ ⇒ ⇒ **不许**写「放行」⇒ ⇒ ⇒ 放行 = 偷偷放宽闸 ⇒ ⇒ ⇒ 那是裁决禁止的。

<!-- AUDIT-SECTION:pcs BEGIN -->
## 库 `pcs`

- 生成时刻：`2026-12-18T05:14:53.530359+00:00`
- 来源模块真相源（8 个）：`PUMP` · `VESSEL` · `HEAT` · `PSV` · `CV` · `COOL_TOWER` · `PSYCHRO` · `OPEN_CHANNEL`
- 样本上限：每项目 20 个 id

### 口径 ① 设备 `sign_status` ≠ `CHECKED`

⇒ 闸：`EQUIP_LIST_PUBLISH_DEVICE_NOT_CHECKED`（409）

_（本库无此类）_

### 口径 ② 来源未知（模块为空 / 不在 8 模块内）

⇒ 闸：`EQUIP_LIST_PUBLISH_SOURCE_UNKNOWN`（409）

_（本库无此类）_

### 口径 ③ 项目零设备行

⇒ 闸：`EQUIP_LIST_PUBLISH_NO_EQUIPMENT`（409）

| 项目号 | 项目 id |
|---|---|
| E2E-0001 | `b563e3e8-ebde-52db-8b1b-87fd9b69c8dc` |

### 口径（词表侧）矩阵 `version_purpose` ∉ 13 值

⇒ 迁移 `p10_029` 归一；**未核旧值** ⇒ 迁移**响亮失败** ⇒ 需人核

_（本库无此类）_

### 附：窗口实际年龄（**时间相关** · 判据 ④）

⇒ 闸：`EQUIP_LIST_PUBLISH_WINDOW_EXPIRED`（409）· 上限 = `MAX_WINDOW_SECONDS`（300 秒）· **声明不能覆盖**

_（本库无此类）_

<!-- AUDIT-SECTION:pcs END -->

<!-- AUDIT-SECTION:pcs_test BEGIN -->
## 库 `pcs_test`

- 生成时刻：`2026-12-18T05:14:54.241908+00:00`
- 来源模块真相源（8 个）：`PUMP` · `VESSEL` · `HEAT` · `PSV` · `CV` · `COOL_TOWER` · `PSYCHRO` · `OPEN_CHANNEL`
- 样本上限：每项目 20 个 id

### 口径 ① 设备 `sign_status` ≠ `CHECKED`

⇒ 闸：`EQUIP_LIST_PUBLISH_DEVICE_NOT_CHECKED`（409）

| 项目号 | 项目 id | 计数 | id 样本 |
|---|---|---|---|
| CE-P36-0be17546 | `26a39f53-b5bf-4b0f-89b5-a2fbcd39bad2` | 1 | `5fcb0f62-8b36-45a1-bf24-c59e92c0b161` |
| CE-P36-23d52ac5 | `cef33c87-ddbf-43c3-a230-0314bd03514b` | 1 | `551e0822-f82f-446c-b596-b14c553fd401` |
| CE-P36-310088d9 | `e7b01b45-3f73-44d5-912b-37d90818c34f` | 1 | `89f6ddec-c006-4f1b-a4db-835b83246e62` |
| CE-P36-34d3797c | `27587672-0bc8-4f3c-a168-7409fcacfcf2` | 1 | `1015da64-0637-492c-981d-b4e183f239dc` |
| CE-P36-4c3e526a | `bad737f7-4094-44c4-9418-6444a8851fb2` | 1 | `1038e728-5a2c-42ea-915b-c271b8cd3598` |
| CE-P36-61856cb7 | `f5392b7e-5c48-46bc-82aa-7e96d54c1f7d` | 1 | `a6947ac9-12eb-45ba-954d-79982aad993c` |
| CE-P36-683ff071 | `9b4f473d-0be2-4036-9200-9669244149bd` | 1 | `02d1646d-d856-4d4c-a503-39c78755937f` |
| CE-P36-76c3c763 | `835d4757-56a9-4d22-b4e1-e54d4fa8d4c4` | 1 | `b3fc5360-834c-400b-b6f0-b40daa3bddd5` |
| CE-P36-7fcaa685 | `8decb46f-dca3-42e5-bb99-1ac2220b57f9` | 1 | `3e7d7e3e-ef9a-4fc2-8a44-9fb19bea3674` |
| CE-P36-8053acb7 | `652d684c-739a-456e-b139-6fd7046af67f` | 1 | `203e6d10-1cbe-4dfa-82aa-3fb0ed9c80df` |
| CE-P36-80c965d8 | `734cb63e-98a7-40a0-9c6a-8321d96f496b` | 1 | `5cd55576-d362-45a9-808b-a3415251e3dc` |
| CE-P36-8ec95aae | `6dad3283-8af7-43af-ac5e-481f7da22fb0` | 1 | `866425c7-e89a-4e06-a6e3-97bc1c5d8d0f` |
| CE-P36-9b676950 | `ccf017fc-9f3c-4a70-ba85-42e9545835bc` | 1 | `e56fd9af-0fa7-4ac5-b23a-ca7e3b89d895` |
| CE-P36-a467a64a | `1b18ed68-039a-4cd9-8191-48850ba09803` | 1 | `669ceea3-e028-4862-a429-0b89723ec46e` |
| CE-P36-b25c4773 | `f2c66820-13bb-4469-8765-b37f3418b08b` | 1 | `b7bbc97e-6a43-4b5a-a99a-f6ae2d4d1be6` |
| CE-P36-bcb60368 | `18f6be96-8a52-4f10-acb5-2aaadcd84ba7` | 1 | `b681b586-a1a7-430f-9d91-bcfd3fec5c34` |
| CE-P36-c0ecff0f | `e25f7f50-1c17-484a-bb77-edf9f9b5da11` | 1 | `c5c3b526-20f8-4741-a517-588c0650ec4c` |

### 口径 ② 来源未知（模块为空 / 不在 8 模块内）

⇒ 闸：`EQUIP_LIST_PUBLISH_SOURCE_UNKNOWN`（409）

| 项目号 | 项目 id | 计数 | id 样本 |
|---|---|---|---|
| CE-P36-0be17546 | `26a39f53-b5bf-4b0f-89b5-a2fbcd39bad2` | 1 | `5fcb0f62-8b36-45a1-bf24-c59e92c0b161` |
| CE-P36-23d52ac5 | `cef33c87-ddbf-43c3-a230-0314bd03514b` | 1 | `551e0822-f82f-446c-b596-b14c553fd401` |
| CE-P36-310088d9 | `e7b01b45-3f73-44d5-912b-37d90818c34f` | 1 | `89f6ddec-c006-4f1b-a4db-835b83246e62` |
| CE-P36-34d3797c | `27587672-0bc8-4f3c-a168-7409fcacfcf2` | 1 | `1015da64-0637-492c-981d-b4e183f239dc` |
| CE-P36-4c3e526a | `bad737f7-4094-44c4-9418-6444a8851fb2` | 1 | `1038e728-5a2c-42ea-915b-c271b8cd3598` |
| CE-P36-61856cb7 | `f5392b7e-5c48-46bc-82aa-7e96d54c1f7d` | 1 | `a6947ac9-12eb-45ba-954d-79982aad993c` |
| CE-P36-683ff071 | `9b4f473d-0be2-4036-9200-9669244149bd` | 1 | `02d1646d-d856-4d4c-a503-39c78755937f` |
| CE-P36-76c3c763 | `835d4757-56a9-4d22-b4e1-e54d4fa8d4c4` | 1 | `b3fc5360-834c-400b-b6f0-b40daa3bddd5` |
| CE-P36-7fcaa685 | `8decb46f-dca3-42e5-bb99-1ac2220b57f9` | 1 | `3e7d7e3e-ef9a-4fc2-8a44-9fb19bea3674` |
| CE-P36-8053acb7 | `652d684c-739a-456e-b139-6fd7046af67f` | 1 | `203e6d10-1cbe-4dfa-82aa-3fb0ed9c80df` |
| CE-P36-80c965d8 | `734cb63e-98a7-40a0-9c6a-8321d96f496b` | 1 | `5cd55576-d362-45a9-808b-a3415251e3dc` |
| CE-P36-8ec95aae | `6dad3283-8af7-43af-ac5e-481f7da22fb0` | 1 | `866425c7-e89a-4e06-a6e3-97bc1c5d8d0f` |
| CE-P36-9b676950 | `ccf017fc-9f3c-4a70-ba85-42e9545835bc` | 1 | `e56fd9af-0fa7-4ac5-b23a-ca7e3b89d895` |
| CE-P36-a467a64a | `1b18ed68-039a-4cd9-8191-48850ba09803` | 1 | `669ceea3-e028-4862-a429-0b89723ec46e` |
| CE-P36-b25c4773 | `f2c66820-13bb-4469-8765-b37f3418b08b` | 1 | `b7bbc97e-6a43-4b5a-a99a-f6ae2d4d1be6` |
| CE-P36-bcb60368 | `18f6be96-8a52-4f10-acb5-2aaadcd84ba7` | 1 | `b681b586-a1a7-430f-9d91-bcfd3fec5c34` |
| CE-P36-c0ecff0f | `e25f7f50-1c17-484a-bb77-edf9f9b5da11` | 1 | `c5c3b526-20f8-4741-a517-588c0650ec4c` |

### 口径 ③ 项目零设备行

⇒ 闸：`EQUIP_LIST_PUBLISH_NO_EQUIPMENT`（409）

| 项目号 | 项目 id |
|---|---|
| CT-P25-07ebf336 | `62fe4277-096c-4164-99c8-5db7774755c4` |
| CT-P25-0871458b | `66156325-ce00-4b8f-aa80-14048f9ff576` |
| CT-P25-10c93493 | `59422d30-fad8-460a-9283-9b591d94bae2` |
| CT-P25-156c1dd0 | `b4c95f08-3437-4ffa-a1af-4a19f672ec42` |
| CT-P25-1fd91fa5 | `c17b8c74-3160-4303-8e01-d905285503a8` |
| CT-P25-571ace4b | `a7b9612a-f714-4a6d-be27-e2d8a8334e84` |
| CT-P25-67e34ae8 | `8eda96d0-2156-4e28-8be7-c970045030d2` |
| CT-P25-76b812dd | `07763ab5-0757-4929-96f4-f183d2b5f38f` |
| CT-P25-823435b2 | `d4feef99-f231-4600-beb0-e88ac1c5c00a` |
| CT-P25-834d56fa | `6f3b56cf-a660-4fe6-8057-0821742cb91c` |
| CT-P25-9089b7ed | `4951f0d9-3958-44ac-874d-b44a9a2087a8` |
| CT-P25-a4a1c159 | `3159f6d8-e924-4af8-a250-72f5c38f2f00` |
| CT-P25-a6188f46 | `4cb813b5-a4c0-4954-bef2-37178fb79f8a` |
| CT-P25-b1731048 | `9cf63bb5-b074-4707-8ad6-a02ddeb99c40` |
| CT-P25-efe0f6c2 | `f9eec236-21ef-48ba-8489-df7950f04625` |
| CT-P25-f48bda96 | `f3ed4bd4-a401-44da-9851-3b98c5bec17e` |
| CT-P25-fddfe173 | `f16aec29-e707-4d81-bf5c-ae35a9fc9b66` |
| FIL-P34-13af8c74 | `dc277fa6-e837-48dc-895f-1bde50e29791` |
| FIL-P34-24f8296b | `e6b9f964-b2a2-4d81-88b3-8106afba14d8` |
| FIL-P34-384ff8a9 | `bf96ca5f-72b6-41c7-9c5d-7689bc03ffa5` |
| FIL-P34-404dccb0 | `3d6c8e56-bedd-4d2e-983a-a34e0b0e3dce` |
| FIL-P34-5cf71696 | `613dacf6-9669-40cc-a700-6fa55e6ecfb1` |
| FIL-P34-5ed23476 | `a98f31c9-8318-4e98-990d-d4afd34026bd` |
| FIL-P34-6299aeb4 | `7a11f0e6-5dae-4d5f-843e-806c9147e3a0` |
| FIL-P34-714b0f17 | `a595fbdb-e057-4db7-86a8-2c97c503ef09` |
| FIL-P34-983c6daf | `9e42452e-e9f9-4b7a-a834-67eadd1fd724` |
| FIL-P34-9e83e74e | `7db31863-aa14-4679-9f57-6ab155bcb7f3` |
| FIL-P34-a92002d4 | `5537831f-66bc-41b4-bb40-dc5ac03d0cd8` |
| FIL-P34-b2b60b26 | `7025ec76-83ce-49f4-868a-60c819941e62` |
| FIL-P34-bb1cd100 | `4630bc60-280e-4473-be00-e2f1950ac5f0` |
| FIL-P34-d965f820 | `542c6599-8022-44a0-b560-bad42455cbfa` |
| FIL-P34-db8de2fb | `1a696078-a14d-4414-8b29-24888a8698f2` |
| FIL-P34-e3426bf0 | `464a67dd-df48-4697-a1a7-919c84ce5223` |
| FIL-P34-eee6cc96 | `33daf99f-4e2d-4455-ac91-4c4992f2ffdd` |
| FLARE-P23-052d1344 | `aca7867e-ace6-49f3-8619-b14803927e0a` |
| FLARE-P23-163b66e5 | `20e36c70-adc6-423c-9c16-e0e327aa08cf` |
| FLARE-P23-1deb7667 | `08859ddb-9353-4956-a4e8-faf6e4b828b2` |
| FLARE-P23-22e02961 | `fe505c1c-1442-4d57-813f-1f2b19ac04cd` |
| FLARE-P23-2ed2774c | `2bb61a32-49b1-43ab-9d34-7a8055404130` |
| FLARE-P23-3f85c74b | `0c21be0a-9e9f-41ef-a694-0c367885c642` |
| FLARE-P23-4e85ffda | `898c86d9-0546-42cf-a92d-feda485e8785` |
| FLARE-P23-5ba03bff | `6011ccab-4c5c-47b1-8ec5-19e929c5476a` |
| FLARE-P23-66a50c8f | `2a00f498-b47c-4eb4-855a-27a8da56acec` |
| FLARE-P23-7845b3bd | `7ac4c723-a4bc-40de-9212-2a1bbd249847` |
| FLARE-P23-79da1813 | `1bda4ffb-2cb6-4269-8337-337a873ef03c` |
| FLARE-P23-8704a0b1 | `d6a3d786-0145-4b3e-b4e7-407ff33b6568` |
| FLARE-P23-9a4e59d7 | `735f1fa9-07a2-4edd-b716-1efbe2d26850` |
| FLARE-P23-c7d4db1c | `82f56795-56ca-48bf-a488-7ef14224174c` |
| FLARE-P23-c8982b81 | `ca83ef46-8659-4b18-875f-aef911b7ace0` |
| FLARE-P23-d2dd1455 | `24e96189-cf9b-4e4b-826c-c1c374ff05e8` |
| FLARE-P23-f6e4b5cd | `196518f8-30d3-4e64-9c49-c51e68e6673e` |
| HEAT-AGG-00c9c109 | `4fe19c6a-98da-4399-8513-f342853c7b69` |
| HEAT-AGG-019866ca | `9dde5bcb-c3cc-4eb0-8ddd-c72084f3caa1` |
| HEAT-AGG-2a5ca374 | `df240116-eb53-4fe8-aeb0-63638a0c9460` |
| HEAT-AGG-3141cc9d | `021a1fd9-3b0b-48b4-b632-de5b5948bd1b` |
| HEAT-AGG-3a3c1c37 | `93f481e4-c9f3-40bd-a900-6ea7d13b1b5e` |
| HEAT-AGG-445ef550 | `c3cabd18-6282-4a26-ab31-4b0c42fd6bca` |
| HEAT-AGG-4dbdfa2d | `9aaf3b0e-d254-4124-b7e4-20ba448a1672` |
| HEAT-AGG-52589474 | `63c45ab8-cda8-4476-b399-f9d2025861ad` |
| HEAT-AGG-6e87162b | `49dc7b7a-9996-4d16-befe-e4ad166690dd` |
| HEAT-AGG-7ff0b082 | `88621cfb-53c5-4009-bc8d-558d1906d6b1` |
| HEAT-AGG-8ed81fb1 | `28e690f1-6077-40ee-848d-9db38eeaec05` |
| HEAT-AGG-a4573df5 | `046e8474-2e5f-4f46-8248-250da3a730cf` |
| HEAT-AGG-b6393558 | `aa750295-4a48-4a8e-9a30-b7bb4d509baa` |
| HEAT-AGG-bea149ea | `5b81b3c5-177b-4047-acbb-2bd503fd7b0c` |
| HEAT-AGG-d325125e | `9f6f5d0c-0d16-428a-a1dc-398b2eefb678` |
| HEAT-AGG-dceaf29d | `18e87ae0-bb61-4ff1-91ac-05387ef7716e` |
| HEAT-AGG-e015bba4 | `f7fc98f1-46ec-4984-b144-c8fa166d798d` |
| OC-P32-0356b7f5 | `2139602d-1a15-4fd3-ad36-b46e6480fd50` |
| OC-P32-12868db7 | `ed089994-4ffe-4078-aeb8-d9d4a00d3a9e` |
| OC-P32-148c416d | `de84b490-2eda-4cbe-9cf0-a5aadd360ad0` |
| OC-P32-1fbb9bcd | `212e159f-bb81-491a-8a0d-9375d91fa911` |
| OC-P32-30560ee9 | `eb7d798f-c060-4dc4-83db-5e141a721297` |
| OC-P32-32a2f379 | `ae342401-7087-4b4a-bc6c-fb4e3d4299d9` |
| OC-P32-3e8d6432 | `5b81745b-e306-4beb-9c39-198c583d2fe5` |
| OC-P32-465651b4 | `57a4e10c-50fb-4fa2-8a1e-f4319ce25ead` |
| OC-P32-6115071a | `b133e3f4-beac-4b62-ad83-e35ce2d81056` |
| OC-P32-6cec8327 | `5f3262c4-edd0-4726-91f8-b3a55f8bbe5c` |
| OC-P32-75a9ee3c | `21d896aa-5633-4f2a-9f61-3742ec8f4290` |
| OC-P32-9e0545a6 | `e4b3ca09-7380-4fd3-b3d5-9144dffca718` |
| OC-P32-b018dcfb | `b884f4d4-c0c0-4957-be79-8dcea3da7db3` |
| OC-P32-b76b1c6e | `01356a55-8151-49b9-8a4f-ac35024516c8` |
| OC-P32-c222aeb4 | `a1580ea2-3913-4d01-b76c-4796f424a894` |
| OC-P32-d6f3d41e | `7f820cec-c63f-4347-b9a9-10b1483b4444` |
| OC-P32-e13a1427 | `b9b48acc-147c-4d04-92b7-9e6334facc17` |
| P-013033b3 | `013033b3-f080-4ada-920c-bac3d358cb4a` |
| P-022762e0 | `022762e0-6e91-4e46-bfa5-90170829585d` |
| P-0a142ba7 | `0a142ba7-5a20-407f-82c5-545ede1f9322` |
| P-0d38f0d3 | `0d38f0d3-0444-4b92-8e0d-a9966bf531b4` |
| P-0f7217c7 | `0f7217c7-40aa-4839-9581-3bd04415a358` |
| P-10c0e6f7 | `10c0e6f7-328a-468a-95ca-a6faa2e27ff2` |
| P-1203079e | `1203079e-2f2e-4b15-a9a8-91cb2fd87ce2` |
| P-13418e30 | `13418e30-3b7b-4148-a7d2-b1bf50ce87c8` |
| P-18a464c7 | `18a464c7-0cc4-41f8-a08e-d3a19b46cdba` |
| P-1c10db30 | `1c10db30-793e-4848-b7b3-cca49127c19c` |
| P-1cccfcc7 | `1cccfcc7-0ec2-4ad6-a8dc-de8da9ad2742` |
| P-1d95b950 | `1d95b950-f6d2-4e97-803b-2120e051eebd` |
| P-20adb224 | `20adb224-940d-425d-879b-e7ee1920960b` |
| P-247e0235 | `247e0235-41eb-48e2-8bab-73a709bee087` |
| P-2b16db99 | `2b16db99-5e6d-4815-865b-6cd2f7fa5e99` |
| _共 243 行 · 本表只列前 100 行_ | | |

### 口径（词表侧）矩阵 `version_purpose` ∉ 13 值

⇒ 迁移 `p10_029` 归一；**未核旧值** ⇒ 迁移**响亮失败** ⇒ 需人核

_（本库无此类）_

### 附：窗口实际年龄（**时间相关** · 判据 ④）

⇒ 闸：`EQUIP_LIST_PUBLISH_WINDOW_EXPIRED`（409）· 上限 = `MAX_WINDOW_SECONDS`（300 秒）· **声明不能覆盖**

_（本库无此类）_

<!-- AUDIT-SECTION:pcs_test END -->
