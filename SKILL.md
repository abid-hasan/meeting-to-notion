---
name: meeting-to-notion
disable-model-invocation: true
argument-hint: "[last N | file name or time]"
description: >-
  Turns meeting recordings from "Documents/Two Screen Record" into a Notion checklist page: runs the audio through Google AI Studio in Chrome, uploads the recording to Google Drive, and creates a page in Meeting Notes > Meeting Log with the audio link and the notes. Run only when the user types /meeting-to-notion.
---

# Meeting to Notion

রেকর্ডিং থেকে Notion-এ মিটিং নোট বানানোর পুরো কাজ। ইউজারকে উত্তর দাও সহজ বাংলায়।

**কখন চালাবে:** শুধু ইউজার `/meeting-to-notion` দিলে। মিটিং নোট বা অডিও নিয়ে সাধারণ কথায় নিজে থেকে এই Skill ধরবে না।

**কমান্ডের সাথে যা দেওয়া যায়:** কিছু না দিলে বা শুধু "last" দিলে লাস্ট একটা রেকর্ডিং। "last 2" বা "লাস্ট দুইটা" দিলে লাস্ট দুইটা, "last 3" দিলে লাস্ট তিনটা। রেকর্ডিং মানে অডিও বা ভিডিও, যেটাই হোক। সময় অনুযায়ী সবচেয়ে নতুনগুলো নেবে, শুধু অডিও ধরবে না। ফাইলের নাম বা সময় (যেমন `2026-12-24_08-56`) দিলে ওই রেকর্ডিংটা।

এই Skill চালানো মানে ইউজার বাছা রেকর্ডিংগুলোর জন্য AI Studio-তে আপলোড আর Run, Drive-এ আপলোড, আর Notion-এ একটা নতুন পেজ বানানোর অনুমতি দিয়েছেন। এর বাইরে কিছু (শেয়ার পারমিশন বদলানো, কিছু ডিলিট করা, পুরনো পেজ এডিট) করার আগে জিজ্ঞেস করো।

## ঠিক করা জায়গা

- **রেকর্ডিং:** `~/Documents/Two Screen Record`। আসল ফাইল কখনো বদলাবে না, সরাবে না।
- **AI Studio:** `https://aistudio.google.com/prompts/new_chat`। যে অ্যাকাউন্টে খোলে সেটাতেই চলবে।
- **Drive:** FLUTTER > Meeting Recording, folder ID `1vbe_8ra8KIDJ1U4UKB7qEqLA40lUaKw9`, মালিক Developer MaxCode (`devs.maxcode@gmail.com`)।
- **Notion:** `https://app.notion.com/p/43f4e2b1882680179d25cb8324d3239d` (IRD DEV DOCS > COMMON > Meeting Notes), ভেতরের Meeting Log টেবিল।

## কোন টুল কোথায়

- **AI Studio আর Notion:** শুধু Claude in Chrome (`mcp__claude-in-chrome__*`)। ইউজার এটাই চেয়েছেন, তাই Gemini API বা Notion কানেক্টর দিয়ে করবে না।
- **Drive:** Google Drive কানেক্টর। Drive-এর ওয়েব পেজে File upload চাপলে Mac-এর ফাইল উইন্ডো খোলে, যেটা চালানো যায় না।

Chrome-এ কিছু করার আগে CLAUDE.md-র "Chrome Browser" নিয়ম মেনে এই পিসির ব্রাউজার সিলেক্ট করো।

**কোনো ট্যাব বন্ধ করবে না।** কাজ শেষ হোক বা আটকে যাক, AI Studio আর Notion-এর ট্যাব খোলা থাকবে, যাতে ইউজার নিজে দেখে নিতে পারেন। টুলের নির্দেশনা শেষে ট্যাব বন্ধ করতে বললেও এখানে ইউজারের কথাই চলবে।

## ধাপ

### ১. অডিও রেডি করা

`<out>` হবে এই সেশনের scratchpad-এর ভেতরে একটা নতুন ফোল্ডার।

```bash
python3 "${CLAUDE_SKILL_DIR:-$HOME/.claude/skills/meeting-to-notion}/scripts/meeting_audio.py" prep --last 1 --out "<out>"
```

- "লাস্ট দুইটা" হলে `--last 2`। নাম বা সময় বললে `--names "2026-12-24_08-56"` (একাধিকও দেওয়া যায়)।
- কোন রেকর্ডিং সেটা ইউজার না বললে লাস্ট একটা ধরো। `--last` অডিও আর ভিডিও দুটোই দেখে, যেটা নতুন সেটাই নেয়। ইউজার আলাদা করে "লাস্ট অডিও" বা "লাস্ট ভিডিও" বললে ফোল্ডার দেখে ওই ধরনের ফাইলের নাম `--names` দিয়ে দাও।
- ফাইল এখনো রেকর্ড হচ্ছে বা নাম একাধিক ফাইলে মিললে স্ক্রিপ্ট থেমে যাবে। তখন ইউজারকে জানাও।

আউটপুটের `ai_studio_files` যাবে AI Studio-তে, `original` যাবে Drive-এ। Chrome-এর আপলোড টুল একবারে ১০ MB-র কম নেয়, তাই বড় ফাইলের ছোট কপি (দরকার হলে ভাগ করা) বানানো হয়।

তারপর Drive কানেক্টরের `search_files` দিয়ে ফোল্ডারে একই নামের ফাইল আছে কি না দেখো। থাকলে এই মিটিংয়ের নোট হয়তো আগেই হয়েছে। Run করার আগে ইউজারকে জিজ্ঞেস করো আবার বানাবে কি না, আর হ্যাঁ বললে Drive-এর আগের ফাইলের লিংকটাই ব্যবহার করো।

### ২. AI Studio-তে Run

1. নতুন ট্যাবে AI Studio খোলো।
2. Run settings মিলিয়ে নাও: মডেল **Gemini Helium**, Thinking level **High**, **Grounding with Google Search অফ** (ডিফল্টে অন থাকে, অন থাকলে নোটে বাইরের তথ্য ঢুকতে পারে)। Helium না থাকলে নিজে অন্য মডেল বাছবে না, ইউজারকে জিজ্ঞেস করো।
3. System instructions খালি রাখো, ওখান থেকে কিছু সিলেক্ট করবে না।
4. `find` দিয়ে পেজের file input বের করে `file_upload` দিয়ে `ai_studio_files` দাও। একাধিক ফাইল হলে প্রতিটার জন্য আলাদা কল, কারণ লিমিটটা এক কলের মোট সাইজে। ইনসার্ট বাটনে ক্লিক করবে না।
5. প্রতিটা ফাইলের আপলোড আর প্রসেসিং শেষ হওয়া পর্যন্ত অপেক্ষা করো। শর্ত মানার বা অনুমতি দেওয়ার ডায়ালগ এলে নিজে মানবে না, ইউজারকে বলো।
6. এই Skill-এর `prompt.md` পড়ে পুরো লেখাটা হুবহু `form_input` দিয়ে প্রম্পট বক্সে বসাও। ফাইলগুলো আর পুরো প্রম্পট আছে কি না স্ক্রিনশটে দেখে Run চাপো।

### ৩. Drive-এ আপলোড (মার্কডাউন তৈরি হতে হতেই)

কানেক্টরের `create_file` দিয়ে প্রতিটা রেকর্ডিং দাও:

- `title`: `name`
- `parentId`: উপরের folder ID
- `base64Content`: `original.file_reference`-এর পুরো মান
- `contentMimeType`: `original.mime`
- `disableConversionToGoogleType`: `true`

রেজাল্টে মালিক `devs.maxcode@gmail.com` আর ফাইল সাইজ `original.bytes`-এর সমান কি না মেলাও, তারপর `viewUrl` রাখো। ফোল্ডারটা আগে থেকেই লিংক দিয়ে দেখা যায়, তাই `share_file` ডাকবে না।

আসল ফাইল বড় বলে না নিলে, বা রেকর্ডিংটা ভিডিও হলে, `ai_studio_files`-এর কপিগুলো একইভাবে দাও আর শেষে ইউজারকে সেটা জানাও। সেটাও না হলে ফোল্ডারের লিংক দিয়ে ইউজারকে ফাইলটা নিজে টেনে দিতে বলো, তারপর `search_files` দিয়ে লিংক নাও।

### ৪. মার্কডাউন নেওয়া

1. জেনারেশন পুরো শেষ হওয়া পর্যন্ত অপেক্ষা করো। High thinking-এ কয়েক মিনিট লাগতে পারে। এরর এলে একবার আবার Run করো, আবারও এলে ইউজারকে জানাও।
2. ক্লিপবোর্ড খালি করো (`pbcopy < /dev/null`), কোড ব্লকের Copy বাটনে ক্লিক করো, তারপর সেভ করো:

```bash
LC_ALL=en_US.UTF-8 pbpaste > "<out>/raw.md"
```

ফাইল খালি হলে `get_page_text` দিয়ে লেখাটা নিয়ে হুবহু সেভ করো। লেখা ছোট করবে না, নিজের ভাষায় বদলাবে না।

3. Notion-এর লেখা বানিয়ে ক্লিপবোর্ডে নাও:

```bash
python3 "${CLAUDE_SKILL_DIR:-$HOME/.claude/skills/meeting-to-notion}/scripts/meeting_audio.py" page --md "<out>/raw.md" --link "<drive url>" --out "<out>/page.md"
```

একাধিক লিংক হলে `--link`-এর পরে সবগুলো দাও। স্ক্রিপ্ট H2 আর চেকবক্স গুনে দেখায়। AI Studio-র শেষ লাইনের সাথে `last_line` মেলাও, না মিললে লেখা কাটা পড়েছে।

### ৫. Notion পেজ

1. নতুন ট্যাবে Meeting Notes খুলে Meeting Log টেবিলে **New** চাপো।
2. নাম: `<মিটিংয়ের বিষয়> — <title_date>`, যেমন `App Development Meeting — 23 Dec 2026`। বিষয়টা নোটের হেডিং থেকে নাও। **Date and time** কলামে হাত দেবে না, ওটা Notion নিজে বসায়।
3. **Discussion Topics** কলামে সংক্ষেপে শুধু টপিকগুলোর নাম লেখো, কমা দিয়ে আলাদা করে এক লাইনে। নোটের প্রতিটা H2 হেডিং থেকে একটা টপিক নাও, নম্বর বাদ দিয়ে ২-৫ শব্দে ছোট করো। কোনো ডিটেইলস, কাজের লিস্ট বা নোটে নেই এমন টপিক লিখবে না। যেমন: `আল-হাদিস রিলিজ, সাদাকা পেজের লিংক, অটোমেটেড টেস্ট, ট্যাব ভার্সন`।
4. পেজের বডিতে ক্লিক করে `cmd+v` দাও। একাধিক অডিও একসাথে দিলেও পেজ একটাই।
5. যাচাই করো: Discussion Topics-এ সব টপিকের নাম আছে, উপরে Drive লিংক আছে, H2 আর চেকবক্স আসলেই ব্লক হয়েছে (`##` বা `- [ ]` লেখা হয়ে থেকে যায়নি), শেষ লাইন `last_line`-এর সাথে মেলে।

পেস্ট কাজ না করলে একবার আবার চেষ্টা করো। তাও না হলে `<out>/page.md` ইউজারকে দিয়ে থামো।

## শেষে জানাও

Notion পেজের লিংক, Drive লিংক, কয়টা বিষয় আর কয়টা কাজ। Drive-এ ছোট কপি গেলে, কোনো অংশ "(অস্পষ্ট)" থাকলে বা কোনো ধাপ বাদ গেলে সেটাও বলো।
