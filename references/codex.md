# Codex-এ চালানোর নিয়ম

SKILL.md-র ধাপ, জায়গা আর ফাইলের নিয়ম একই থাকবে। শুধু নিচের জিনিসগুলো Codex-এ আলাদা। দুই জায়গায় আলাদা কথা থাকলে এই ফাইলেরটা মানবে।

## শুরুতে

- চালানোর নিয়ম: `$meeting-to-notion`, `$meeting-to-notion last 2`, `$meeting-to-notion 2026-12-24_08-56`।
- `<skill>` মানে যে ফোল্ডার থেকে SKILL.md পড়েছ। স্ক্রিপ্ট চালাবে `python3 "<skill>/scripts/meeting_audio.py" ...` দিয়ে।
- `<out>` হবে `mktemp -d` দিয়ে বানানো নতুন ফোল্ডার।
- Chrome plugin (`chrome@openai-bundled`) আর Google Drive plugin দুটোই লাগবে। একটা না থাকলে শুরুতেই ইউজারকে জানিয়ে থামো।
- `google_drive.get_profile` দিয়ে অ্যাকাউন্ট দেখো। `devs.maxcode@gmail.com` না হলে কিছু আপলোড করার আগে ইউজারকে জিজ্ঞেস করো।

## Chrome

- AI Studio আর Notion শুধু Chrome plugin দিয়ে, এই পিসির Chrome-এ। Codex-এর ভেতরের ব্রাউজার বা Notion plugin দিয়ে করবে না। একাধিক Chrome দেখালে কোনটা, ইউজারকে জিজ্ঞেস করো।
- Codex নিজের খোলা ট্যাব কাজ শেষে বন্ধ করে দেয়। তাই যে টার্নেই থামো, তার আগে AI Studio আর Notion দুটো ট্যাবেই `tab.markDeliverable()` দাও। ইউজারের উত্তরের জন্য থামলে `tab.markHandoff()` দাও।
- Codex আপলোডের আগে অনুমতি চাইলে একবারেই চাও: কোন ফাইল, AI Studio-তে যাবে, আর Notion-এ নোট বসবে।

## AI Studio-তে ফাইল দেওয়া

`file_upload` টুল নেই, তাই file chooser দিয়ে দাও। এখানে ইনসার্ট বাটনে ক্লিক করা যাবে, কারণ `waitForEvent` আগে চালু থাকলে Mac-এর ফাইল উইন্ডো আটকে থাকে না।

```js
const chooserPromise = tab.playwright.waitForEvent("filechooser", { timeout: 10000 });
// input[type="file"]-এ ক্লিক করো। ওটা লুকানো থাকলে আগে ইনসার্ট মেনু খোলো, তারপর এই লাইনগুলো চালিয়ে Upload files চাপো।
const chooser = await chooserPromise;
await chooser.setFiles(["<files-এর path>"]);
```

একটা করে ফাইল দাও, ক্রম অনুযায়ী। আপলোড না হলে ইউজারকে বলো `chrome://extensions`-এ ChatGPT extension-এর Details থেকে "Allow access to file URLs" চালু করতে।

## Drive

- আগের ফাইল খোঁজা: `google_drive.search`, `special_filter_query_str`-এ `'<folder ID>' in parents and name contains '<তারিখ-সময়>' and trashed = false`।
- আপলোড: প্রতিটা ফাইলের জন্য `google_drive.upload_file`। `file_uri`-তে ফাইলের পুরো path, `parent_folder_id`-তে folder ID, `file_name`-এ `name`, `mime_type`-এ `mime`। `file_reference` লাগবে না, ওটা Claude-এর জন্য। `import_*` টুল দিয়ে দেবে না।
- এরপর `google_drive.get_file_metadata` দিয়ে মালিক, সাইজ আর লিংক মেলাও। লিংক নিজে বানিয়ে লিখবে না।

## ক্লিপবোর্ড

Codex-এর ট্যাবের ক্লিপবোর্ড Mac-এর ক্লিপবোর্ড থেকে আলাদা। তাই `pbcopy` বা `pbpaste`-এর উপর ভরসা করবে না।

- AI Studio থেকে নেওয়া: Copy বাটনে ক্লিক করে `await tab.clipboard.readText()`, তারপর হুবহু `<out>/raw.md`-তে সেভ করো। ফাঁকা এলে পেজের কোড ব্লক থেকে লেখাটা নাও।
- Notion-এ বসানো: `<out>/page.md`-র পুরো লেখা `await tab.clipboard.writeText(...)` দিয়ে দাও, তারপর পেজের বডিতে `cmd+v`।
- Date and time: `2026-12-29 09:12` এই ফরম্যাটে `writeText` করে ঘরে পেস্ট করো।
