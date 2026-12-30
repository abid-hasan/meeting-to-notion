# Codex-এ চালানোর নিয়ম

SKILL.md-র ধাপ, জায়গা আর ফাইলের নিয়ম একই থাকবে। শুধু নিচের জিনিসগুলো Codex-এ আলাদা। দুই জায়গায় আলাদা কথা থাকলে এই ফাইলেরটা মানবে।

## শুরুতে

- চালানোর নিয়ম: `$meeting-to-notion`, `$meeting-to-notion last 2`, `$meeting-to-notion 2026-12-24_08-56`।
- `<skill>` মানে যে ফোল্ডার থেকে SKILL.md পড়েছ। স্ক্রিপ্ট চালাবে `python3 "<skill>/scripts/meeting_audio.py" ...` দিয়ে।
- `<out>` হবে `mktemp -d` দিয়ে বানানো নতুন ফোল্ডার।
- Chrome plugin (`chrome@openai-bundled`) আর Google Drive plugin দুটোই লাগবে। একটা না থাকলে শুরুতেই ইউজারকে জানিয়ে থামো।
- `google_drive.get_profile` দিয়ে অ্যাকাউন্ট দেখো। ইমেইলটা কোডে `email === "devs.maxcode@gmail.com"` দিয়ে মেলাও, চোখে দেখে না। মিললে কোনো প্রশ্ন না করে এগোও। না মিললেই শুধু আপলোডের আগে ইউজারকে জিজ্ঞেস করো।
- প্রথম আপডেটেই এক লাইনে জানাও যে ফাইল আপলোডের জন্য `chrome://extensions`-এ ChatGPT extension-এর Details থেকে "Allow access to file URLs" চালু থাকতে হবে। উত্তরের জন্য থামবে না।
- ইউজারকে এমন কাজ করতে বলবে না যেটা নিজে করতে পারো, যেমন Notion-এর লেখায় ক্লিক করা।

## Chrome

- AI Studio আর Notion শুধু Chrome plugin দিয়ে, এই পিসির Chrome-এ। Codex-এর ভেতরের ব্রাউজার বা Notion plugin দিয়ে করবে না। একাধিক Chrome দেখালে কোনটা, ইউজারকে জিজ্ঞেস করো।
- Codex নিজের খোলা ট্যাব কাজ শেষে বন্ধ করে দেয়। তাই যে টার্নেই থামো, তার আগে AI Studio আর Notion দুটো ট্যাবেই `tab.markDeliverable()` দাও। ইউজারের উত্তরের জন্য থামলে `tab.markHandoff()` দাও।
- Codex আপলোডের আগে অনুমতি চাইলে একবারেই চাও: কোন ফাইল, AI Studio-তে যাবে, আর Notion-এ নোট বসবে।

## AI Studio-র সেটিংস

পেজের snapshot-এ সুইচ অন না অফ সেটা দেখা যায় না। Run-এর আগে এটা চালিয়ে দেখো Grounding `false` কি না, আর স্ক্রিনশটে মিলিয়ে নাও:

```js
await tab.playwright.evaluate(() => [...document.querySelectorAll('[role=switch]')].map(e => [e.getAttribute('aria-label'), e.getAttribute('aria-checked')]));
```

## AI Studio-তে ফাইল দেওয়া

`file_upload` টুল নেই, তাই file chooser দিয়ে দাও। এখানে ইনসার্ট বাটনে ক্লিক করা যাবে, কারণ `waitForEvent` আগে চালু থাকলে Mac-এর ফাইল উইন্ডো আটকে থাকে না।

```js
const chooserPromise = tab.playwright.waitForEvent("filechooser", { timeout: 10000 });
// input[type="file"]-এ ক্লিক করো। ওটা লুকানো থাকলে আগে ইনসার্ট মেনু খোলো, তারপর এই লাইনগুলো চালিয়ে Upload files চাপো।
const chooser = await chooserPromise;
await chooser.setFiles(["<files-এর path>"], { timeout: 12000 });
```

একটা করে ফাইল দাও, ক্রম অনুযায়ী। এই `js` কলে `timeout_ms: 25000` দাও। টাইমআউট ছাড়া পারমিশন বন্ধ থাকলে কলটা ১০ মিনিট আটকে থাকে।

আপলোড না হলে সাথে সাথে ইউজারকে "Allow access to file URLs" চালু করতে বলে থামো। চালু করলে extension রিলোড হয়, আগের ব্রাউজার আর ট্যাব আর ধরা যায় না। তখন `cua.getState()` দিয়ে নতুন ব্রাউজার নাও, আর `browser.user.claimTab(...)` দিয়ে আগের AI Studio ট্যাবটাই ধরো।

## Drive

- আগের ফাইল খোঁজা: `google_drive.search`, `special_filter_query_str`-এ `name contains '<তারিখ-সময়>' and trashed = false`। `'<folder ID>' in parents` দেবে না, ওটা দিলে ভরা ফোল্ডারেও ফাঁকা রেজাল্ট আসে। Run-এর আগে Meeting Log-এও দেখো ওই তারিখ-সময়ের রো আছে কি না।
- আপলোড: প্রতিটা ফাইলের জন্য `google_drive.upload_file`। `file_uri`-তে ফাইলের পুরো path, `parent_folder_id`-তে folder ID, `file_name`-এ `name`, `mime_type`-এ `mime`। `file_reference` লাগবে না, ওটা Claude-এর জন্য। `import_*` টুল দিয়ে দেবে না।
- এরপর `google_drive.get_file_metadata` দিয়ে সাইজ, ফোল্ডার আর লিংক মেলাও। প্যারামিটারের নাম `fileId`, `file_id` না। মালিক না দেখালে সমস্যা নেই, অ্যাকাউন্ট শুরুতেই মেলানো হয়েছে। লিংক নিজে বানিয়ে লিখবে না।

## মার্কডাউন নেওয়া

Codex-এর ট্যাবের ক্লিপবোর্ড Mac-এর ক্লিপবোর্ড থেকে আলাদা। তাই `pbcopy` বা `pbpaste`-এর উপর ভরসা করবে না।

1. Copy বাটনে ক্লিক করে `await tab.clipboard.readText()`। ফাঁকা এলে কোড ব্লকের "Expand code snippet" চাপো, তারপর `tab.playwright.locator('pre').innerText()` নাও। ব্লক বন্ধ থাকলে লেখা ফাঁকা আসে।
2. পুরো লেখাটা হুবহু `<out>/raw.md`-তে সেভ করো, তারপর স্ক্রিপ্টের `page` চালিয়ে `<out>/page.md` বানাও। দুটো ফাইল না হওয়া পর্যন্ত Notion-এ নতুন পেজ বানাবে না।

## Notion-এ লেখা

Notion-এ লাইনে ক্লিক করলে কার্সর লাইনে বসে, কিন্তু ফোকাস থাকে পুরো পেজের এডিটরে। তাই পেজের বডিতে `locator.press()` বা `locator.fill()` করবে না, সবসময় "Element is not focused" বা "target token mismatch" আসবে। ক্লিক করে `null` দিয়ে কিবোর্ড চালাও, তাহলে যেখানে কার্সর সেখানেই যায়।

**নাম আর কলাম:** এগুলোতে `fill()` চলে। New চাপলে পেজ পাশে খোলে, তাই `getByLabel('Side Peek')`-এর ভেতরে খোঁজো। নামের ঘরে "Meeting template" লেখা থাকে।

**Date and time:** ঘরে ক্লিক করো, তারিখের ঘরে রেকর্ডিংয়ের তারিখ দাও (যেমন `Dec 30, 2026`), **Include time** চালু করো, সময়ের ঘরে `8:11 AM` লিখে Enter। আগে থেকে আজকের তারিখ বসানো থাকে, তাই পুরনো রেকর্ডিং হলে তারিখ বদলাতেই হবে।

**বডি:** "Open in full page" দিয়ে পুরো পেজ খোলো, তারপর:

```js
// pageMd = <out>/page.md-র পুরো লেখা, হুবহু
await tab.playwright.getByText("জেনারেটেড নোট এখানে বসান").click();
await tab.pressKey(null, "super+a"); // একবার, শুধু ওই লাইনের লেখা সিলেক্ট হয়
await tab.paste(null, pageMd, { format: "text" });
```

- পেস্টের আগে `pageMd.length` স্ক্রিপ্টের `characters`-এর সাথে মেলাও, যাতে লেখা কাটা না পড়ে।
- পেস্টের পরে `.notion-to_do-block` গুনে দেখো, স্ক্রিপ্টের `checkboxes`-এর সমান হবে। Notion শুধু স্ক্রিনের কাছের ব্লক লোড করে, তাই নিচ পর্যন্ত স্ক্রল করতে করতে `data-block-id` ধরে গুনবে।
- চেকবক্স না হয়ে `- [ ]` লেখা হয়ে থাকলে `super+z` দিয়ে ফেরাও, তারপর একই জায়গায় `{ format: "md" }` দিয়ে একবার চেষ্টা করো।
- তারপর উপরের চারটা নমুনা লাইন মোছো: `pressKey(null, "Escape")`, "মিটিং অডিও" লাইনে ক্লিক, `pressKey(null, "Escape")`, `pressKey(null, "shift+Down")` তিনবার। `.notion-selectable-halo` দিয়ে দেখো ঠিক ওই চারটাই সিলেক্ট হয়েছে, তারপর `pressKey(null, "BackSpace")`।
- তাও না হলে `<out>/page.md` ইউজারকে দিয়ে থামো।
