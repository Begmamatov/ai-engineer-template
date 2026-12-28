# AI Engineer Template · 0.2.0

Har yangi loyiha uchun bir xil tartib. Avval muammo va texnik qarorlarni hujjatlashtiring, so‘ng profilni tekshirib, kodga o‘ting.

[English README](https://github.com/Begmamatov/ai-engineer-template/blob/main/README.md)

## Boshlash

Template nusxasida ishlang. Python 3.13, JavaScript uchun Node 22+ kerak. Template testlari ikkala vositani ishlatadi. Tashqi paket talab qilinmaydi.

1. [Vision](docs/vision.md) ichida real foydalanuvchi, muammo, bitta asosiy oqim, MVP chegarasi va o‘lchovni yozing.
2. [Stack ADR](docs/decisions/001-stack.md) uchun ikki variantni narx, xizmat ko‘rsatish, tajriba va kichik sinov natijasi bo‘yicha taqqoslang. Taxminni dalil deb yozmang.
3. Quyidagi jadvaldan bitta mos profilni tanlang. Mos profil yo‘q bo‘lsa avval yangi profilni test bilan qo‘shing.

| Tur | Stack belgisi | Arxitektura belgisi | Majburiy tekshiruv |
|---|---|---|---|
| api | [python] yoki [javascript] | [modular] | Qatlam importlari, sintaksis, test |
| cli | [python] yoki [javascript] | [simple] | Sintaksis va test |
| web | [javascript] | [simple] | ESM sintaksisi va Node testi |

Masalan, API uchun bir marta ishga tushiring.

```sh
python3 tools/engine.py init MyService api python
```

4. [Arxitektura](docs/architecture.md), [arxitektura ADR](docs/decisions/002-architecture.md) va yaratilgan specs/001/spec.md ni to‘ldiring. Har ikkala ADR tanlovida jadvaldagi tegishli belgini qavs bilan yozing. Har bo‘limga kamida 15 belgi kerak. Har bo‘limda uchta turli so‘z bo‘lsin, matnlar takrorlanmasin. TODO qolmasin.

   `specs/001/files.txt` ga har bir kod va test faylining aniq yo‘lini alohida satrda yozing. Python API misoli:

   ```text
   src/domain/core.py
   checks/test_core.py
   ```

   JavaScript API uchun `src/domain/core.mjs` va `checks/core.test.mjs` yozing. CLI yoki web uchun domain/ qismini olib tashlang. Yangi funksiyaga kamida uch xonali raqam bering. Masalan, specs/002/ ichiga templates/spec.md nusxasi va alohida files.txt qo‘shing.
5. Agent quyidagi buyruq bilan papkalar, qarorlar, profil sozlamalari va skill nusxalarini tekshiradi.

```sh
python3 tools/engine.py plan
```

6. Mas’ul inson qarorni ko‘rib chiqadi. Muqobil nega rad etildi? Oqimda xatoni qanday tiklaymiz? Qabul mezonini qanday inkor qilish mumkin? Javoblar yetarli bo‘lsa Owner o‘rniga ismingizni yozing. Terminal so‘raganda avval base, keyingi buyruqda 001 kiriting.

```sh
python3 tools/engine.py approve base Owner
python3 tools/engine.py approve 001 Owner
python3 tools/engine.py ready
```

7. PASS ready dan so‘ng test va kod yozing. API uchun src/domain biznes qoidalari, src/application jarayonlar, src/adapters tashqi ulanishlar uchun. Domain yuqori qatlamlarni, application esa adapterni import qilmaydi. CLI va web uchun src yetarli. Python testlari checks/test_*.py, Node testlari checks/*.test.mjs ichida bo‘ladi. JS kodini .mjs formatida saqlang.

```sh
python3 tools/engine.py verify
python3 -m unittest discover -s tests
```

8. PR ichida mezon, natija, qolgan xavf va qaytarish yo‘lini yozing. approvals/ papkasini commitga qo‘shing. CI kodsiz bosqichda rejani, kod paydo bo‘lgach tasdiqlar va testlarni tekshiradi.

Fayl yozishdan oldin `python3 tools/engine.py ready --path src/domain/core.py` ishlating. Lokal CI uchun `python3 tools/engine.py ci` buyrug‘ini bajaring. Template testlari uchun macOS yoki Linux kerak.

SCOPE-01 tasdiqlangan ro‘yxatlarga kirmagan yangi fayllarni bloklaydi. Umumiy fayl ichidagi o‘zgarish va o‘chirishlarni reviewer tekshiradi. Claude Code hook boshqa agentlarda ishlamaydi. v0.1 dan yangilaganda avvalgi approval.json o‘rniga mavjud fayllarni ro‘yxatga kiritib, base va spec uchun qayta tasdiq oling.

## Agentga birinchi topshiriq

> AGENTS.md ni o‘qi. G‘oyam — … . Foydalanuvchi va MVP chegarasini aniqlab, ikki stackni solishtir. Qarorimdan keyin profilni yarat. Hujjatlar va birinchi specni tayyorla. plan natijasini ko‘rsat. Tasdiqni menga qoldir. Hozircha kod yozma.

## Chegaralar

Tasdiq xeshi o‘zgarishni aniqlaydi. U imzo emas. Fayl yozishni to‘sish, shaxsni tekshirish va merge himoyasi uchun hostingda alohida review va required checks kerak. Validator matn mazmunini baholamaydi. Python AST va JS import andozasi oddiy bog‘liqliklarni tekshiradi. Dinamik importlar va barcha aliaslar qamralmaydi. Web profilida brauzer testi yo‘q.

## Standartni rivojlantirish

[Reja](ROADMAP.md) da yangi ID oching. Avval buzilgan misol, keyin qoida, mos skill va tekshiruv qo‘shing. profiles/ tur va vositalarni, catalog/ skill manbasini, tools/engine.py tekshiruvlarni, templates/ hujjat sarlavhalarini saqlaydi. Yangi til uchun alohida tekshiruvchi va CI muhiti kerak. [Skill katalogi](SKILLS.md) va [agent tartibi](AGENTS.md) ni yangilang. Yangi loyiha vazifalarini ROADMAP.md da alohida P-prefiks bilan yuriting.
