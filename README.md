# AI Engineer Template · 0.7.1

Har yangi loyiha uchun bir xil tartib. Avval muammo va texnik qarorlarni hujjatlashtiring, so‘ng profilni tekshirib, kodga o‘ting.

[English README](https://github.com/Begmamatov/ai-engineer-template/blob/main/README.md)

[Versiyalar rejasi](ROADMAP.md#release-plan) · [Birinchi vazifa](ROADMAP.md#start-here) · [v0.8](ROADMAP.md#v08) · [v0.9](ROADMAP.md#v09) · [v1.0](ROADMAP.md#v10) · [Takliflar](ROADMAP.md#v11)

## Ishni boshqa agentda davom ettirish

Loyiha yaratilgach `python3 tools/engine.py context 001 plan` buyrug‘ini bajaring. Monorepo frontend qismidagi xato uchun `python3 tools/engine.py context 001 bug --area frontend --budget 8000` ishlating. Natijada tasdiqlar, kerakli skill’lar, hujjatlar va oxirgi tegishli sessiya yozuvi chiqadi.

Agentni almashtirishdan oldin bajarilgan ish va keyingi qadamni yozing.

```sh
python3 tools/engine.py handoff 001 --done "API tekshirildi" --next "Xato holatlariga test yozish" --evidence "Testlar hali bajarilmadi"
python3 tools/engine.py context 001 review
```

Ikkala sessiyada bir xil spec va hududni tanlang. Standart limit 12 000 UTF-8 bayt. Kontekst kod yozishga ruxsat bermaydi. [Bilimlar qo‘llanmasi](knowledge/README.md) da yozuvlar, manba o‘zgarishi va maxfiylik cheklovlari bayon qilingan.

## Muhandislik nazorati va skill tajribalari

- Spring va fullstack loyihalarida Maven verify orqali Checkstyle, ArchUnit va yuqori ustuvorlikdagi SpotBugs tekshiruvlari ishlaydi. tools/java va tools/checkstyle.xml ni saqlang.
- Fullstack Flyway ishlatadi. Avvalgi migratsiyani o‘zgartirmang. backend/src/main/resources/db/migration ichiga yangi raqamli SQL fayl qo‘shing. Namuna testi vaqtinchalik PostgreSQL bazasida migratsiya tarixini tekshiradi.
- Git bazasi yuklangach `python3 tools/compat.py origin/main` buyrug‘ini bajaring. CI o‘chirilgan endpointlar, ayrim parametr va sxema o‘zgarishlari hamda eski SQL migratsiyalarini tekshiradi. Umumiy sxemaga qo‘shimcha kiritish ham tekshiruvni to‘xtatishi mumkin. OpenAPI holatlarining hammasi qamralmagan.
- CI ichida uchta mahalliy Semgrep qoidasi ishlaydi. Trivy maxfiy ma’lumot va konfiguratsiyani tekshiradi. Merge nazorati uchun GitHub sozlamalarida scan va verify majburiy bo‘lishi kerak.
- `python3 tools/evaluate.py evals/example.jsonl` buyrug‘i **sun’iy** ma’lumotda hisobot yaratadi. Haqiqiy natijalar uchun [tajriba tartibi](evals/README.md) bilan tanishing. Pullik so‘rov yuborilmaydi.
- Yozib olingan natijalarni hisobotdan oldin `python3 tools/observations.py FAYL` bilan tekshiring. [Versiyalangan format](evals/README.md#observation-format) muvaffaqiyatsiz urinish, qayta urinish va timeout’larni saqlaydi. Noma’lum sarf yozuvda ham, hisobotda ham null bo‘ladi. Uning o‘rniga nol yozilmaydi.
- [Juft sinovlarni](evals/README.md#run-paired-trials) modelsiz sinab ko‘rish uchun `python3 tools/trials.py evals/experiment.example.json offline-check` buyrug‘ini bajaring. Har bir urinish toza repo va tashqi grader bilan ishlaydi. Xato, qayta urinish va timeout’lar saqlanadi. Xarajat limitiga yetganda sinov to‘xtaydi. Haqiqiy model bilan ishlashdan oldin limitni inson terminalda tasdiqlaydi. [Claude Code](evals/README.md#run-claude-code) ulangan va birinchi pullik juftlikka tayyor.
- [Hisobot](evals/README.md#read-the-report) namuna hajmi, noaniqlik va yetishmayotgan ma’lumotni ko‘rsatadi. Skill yaxshi yoki yomon degan xulosa kamida oltita vazifa buni tasdiqlagandagina chiqadi.

## Sifat nazorati va skill tanlash

Loyihani yaratgach `python3 tools/engine.py skills plan` buyrug‘ini bajaring. Monorepo frontend qismida xatoni tuzatish uchun `python3 tools/engine.py skills bug --area frontend` ishlating. [Skill qo‘llanmasi](SKILLS.md) da to‘rtta vazifa turi, versiyalar va bog‘liqliklar ko‘rsatilgan. Natijadagi fayllarni tartib bilan o‘qing.

Spring va fullstack profillari Java qatlamlarini bir xil tekshiradi. React, Next.js va fullstack uchun ESLint, Hooks va TypeScript strict ishlaydi. Fullstack profilida tiplar yaratilishidan oldin OpenAPI tekshiriladi. Python CI tekshiruvlari uchun virtual muhitda `python3 -m pip install -r tools/quality.txt` va `python3 tools/python_quality.py` buyruqlarini bajaring. Python loyihasida requirements.txt bo‘lsa, pip-audit ham ishlaydi. Har bir tekshiruv yaxshi loyihada o‘tib, xato loyihada to‘xtashini ko‘rish uchun gitleaks o‘rnating va shu muhitda `python3 -m unittest discover -s tests -p smoke_python.py` buyrug‘ini bajaring.

Mavjud loyihani qayta boshlamang. Avval alohida nusxada yangi konfiguratsiya va skill fayllarini solishtiring. Lockfile ni yangilang va tasdiqlarni yangilashdan oldin o‘zgarishlarni tekshiring.

## Spring Boot va React bitta repoda

Python 3.13, Java 21, Maven 3.9, Node 24 va Docker Compose v2+ kerak. Yangi template nusxasining ildizida bajaring.

```sh
python3 tools/engine.py init MyApp fullstack fullstack
npm --prefix frontend install
```

docs/vision.md, docs/architecture.md, ikkala ADR va specs/001/spec.md ni to‘ldiring. Stack uchun [fullstack], arxitektura uchun [monorepo] yozing. specs/001/files.txt ichidagi fayllarni tekshiring. Namuna ilova PostgreSQL bazasi nomini ko‘rsatadi. Ikki tasdiqni loyiha egasi terminalda beradi. So‘ralganda avval base, keyin 001 yozing.

```sh
python3 tools/engine.py plan
python3 tools/engine.py approve base Owner
python3 tools/engine.py approve 001 Owner
python3 tools/engine.py ready
python3 tools/engine.py starter
```

starter mavjud fayllarni almashtirmaydi. DB_PASSWORD ni maxfiy .env faylida saqlang. Yangi loyihada .env bo‘lmasa, birinchi buyruqni bir marta bajaring.

```sh
(umask 077; set -C; echo "DB_PASSWORD=$(openssl rand -hex 24)" > .env)
python3 tools/engine.py verify
docker compose up -d
```

Servislar ishga tushgach http://127.0.0.1:8080 ni oching. Nginx Vite natijasini ko‘rsatadi va /api/ so‘rovlarini Spring Boot’ga uzatadi. Faqat web porti lokal ochiladi. `docker compose down` bazadagi ma’lumotni saqlab qoladi. Bir xil volume uchun parolni saqlang. Kodni o‘zgartirgach konteynerlarni to‘xtating, verify ni bajaring va qayta ishga tushiring.

Avval contracts/openapi.json ni yangilang. `npm --prefix frontend run generate` orqali frontend/src/generated/api.ts ni yarating. openapi-fetch klienti shu tiplardan foydalanadi. Lockfile va generatsiya qilingan tiplarni commitga qo‘shing. Kontrakt yoki konfiguratsiya o‘zgarsa base tasdig‘ini yangilang. Yangi funksiya uchun alohida raqamli spec va files.txt oching. CI namuna ilovani vaqtinchalik bazada Chrome orqali tekshiradi. Production oldidan namuna endpointini almashtiring.

## Boshlash

Template nusxasida ishlang. Python 3.13, JavaScript uchun Node 24 kerak. Template testlari ikkala vositani ishlatadi. Framework sinovlari uchun Java 21, Maven 3.9, Node 24 (npm 11) va Maven Central hamda npm bilan aloqa kerak.

1. [Vision](docs/vision.md) ichida real foydalanuvchi, muammo, bitta asosiy oqim, MVP chegarasi va o‘lchovni yozing.
2. [Stack ADR](docs/decisions/001-stack.md) uchun ikki variantni narx, xizmat ko‘rsatish, tajriba va kichik sinov natijasi bo‘yicha taqqoslang. Taxminni dalil deb yozmang.
3. Quyidagi jadvaldan bitta mos profilni tanlang. Mos profil yo‘q bo‘lsa avval yangi profilni test bilan qo‘shing.

| Tur | Stack belgisi | Arxitektura belgisi | Majburiy tekshiruv |
|---|---|---|---|
| api | [spring] | [modular] | Java 21, Spring Boot 4.2, JUnit, Maven clean verify |
| web | [react] | [simple] | Strict TypeScript, Vitest, Vite build |
| web | [next] | [simple] | ESLint, strict TypeScript, Next.js build, Chrome’da Playwright |
| api | [python] yoki [javascript] | [modular] | Qatlam importlari, sintaksis, test |
| cli | [python] yoki [javascript] | [simple] | Sintaksis va test |
| web | [javascript] | [simple] | ESM sintaksisi va Node testi |

#[Versiyalar rejasi](ROADMAP.md#release-plan) · [Birinchi vazifa](ROADMAP.md#start-here) · [v0.8](ROADMAP.md#v08) · [v0.9](ROADMAP.md#v09) · [v1.0](ROADMAP.md#v10) · [Takliflar](ROADMAP.md#v11)

## Ishni boshqa agentda davom ettirish

Loyiha yaratilgach `python3 tools/engine.py context 001 plan` buyrug‘ini bajaring. Monorepo frontend qismidagi xato uchun `python3 tools/engine.py context 001 bug --area frontend --budget 8000` ishlating. Natijada tasdiqlar, kerakli skill’lar, hujjatlar va oxirgi tegishli sessiya yozuvi chiqadi.

Agentni almashtirishdan oldin bajarilgan ish va keyingi qadamni yozing.

```sh
python3 tools/engine.py handoff 001 --done "API tekshirildi" --next "Xato holatlariga test yozish" --evidence "Testlar hali bajarilmadi"
python3 tools/engine.py context 001 review
```

Ikkala sessiyada bir xil spec va hududni tanlang. Standart limit 12 000 UTF-8 bayt. Kontekst kod yozishga ruxsat bermaydi. [Bilimlar qo‘llanmasi](knowledge/README.md) da yozuvlar, manba o‘zgarishi va maxfiylik cheklovlari bayon qilingan.

## Muhandislik nazorati va skill tajribalari

- Spring va fullstack loyihalarida Maven verify orqali Checkstyle, ArchUnit va yuqori ustuvorlikdagi SpotBugs tekshiruvlari ishlaydi. tools/java va tools/checkstyle.xml ni saqlang.
- Fullstack Flyway ishlatadi. Avvalgi migratsiyani o‘zgartirmang. backend/src/main/resources/db/migration ichiga yangi raqamli SQL fayl qo‘shing. Namuna testi vaqtinchalik PostgreSQL bazasida migratsiya tarixini tekshiradi.
- Git bazasi yuklangach `python3 tools/compat.py origin/main` buyrug‘ini bajaring. CI o‘chirilgan endpointlar, ayrim parametr va sxema o‘zgarishlari hamda eski SQL migratsiyalarini tekshiradi. Umumiy sxemaga qo‘shimcha kiritish ham tekshiruvni to‘xtatishi mumkin. OpenAPI holatlarining hammasi qamralmagan.
- CI ichida uchta mahalliy Semgrep qoidasi ishlaydi. Trivy maxfiy ma’lumot va konfiguratsiyani tekshiradi. Merge nazorati uchun GitHub sozlamalarida scan va verify majburiy bo‘lishi kerak.
- `python3 tools/evaluate.py evals/example.jsonl` buyrug‘i **sun’iy** ma’lumotda hisobot yaratadi. Haqiqiy natijalar uchun [tajriba tartibi](evals/README.md) bilan tanishing. Pullik so‘rov yuborilmaydi.
- Yozib olingan natijalarni hisobotdan oldin `python3 tools/observations.py FAYL` bilan tekshiring. [Versiyalangan format](evals/README.md#observation-format) muvaffaqiyatsiz urinish, qayta urinish va timeout’larni saqlaydi. Noma’lum sarf yozuvda ham, hisobotda ham null bo‘ladi. Uning o‘rniga nol yozilmaydi.
- [Juft sinovlarni](evals/README.md#run-paired-trials) modelsiz sinab ko‘rish uchun `python3 tools/trials.py evals/experiment.example.json offline-check` buyrug‘ini bajaring. Har bir urinish toza repo va tashqi grader bilan ishlaydi. Xato, qayta urinish va timeout’lar saqlanadi. Xarajat limitiga yetganda sinov to‘xtaydi. Haqiqiy model bilan ishlashdan oldin limitni inson terminalda tasdiqlaydi. [Claude Code](evals/README.md#run-claude-code) ulangan va birinchi pullik juftlikka tayyor.
- [Hisobot](evals/README.md#read-the-report) namuna hajmi, noaniqlik va yetishmayotgan ma’lumotni ko‘rsatadi. Skill yaxshi yoki yomon degan xulosa kamida oltita vazifa buni tasdiqlagandagina chiqadi.

## Sifat nazorati va skill tanlash

Loyihani yaratgach `python3 tools/engine.py skills plan` buyrug‘ini bajaring. Monorepo frontend qismida xatoni tuzatish uchun `python3 tools/engine.py skills bug --area frontend` ishlating. [Skill qo‘llanmasi](SKILLS.md) da to‘rtta vazifa turi, versiyalar va bog‘liqliklar ko‘rsatilgan. Natijadagi fayllarni tartib bilan o‘qing.

Spring va fullstack profillari Java qatlamlarini bir xil tekshiradi. React, Next.js va fullstack uchun ESLint, Hooks va TypeScript strict ishlaydi. Fullstack profilida tiplar yaratilishidan oldin OpenAPI tekshiriladi. Python CI tekshiruvlari uchun virtual muhitda `python3 -m pip install -r tools/quality.txt` va `python3 tools/python_quality.py` buyruqlarini bajaring. Python loyihasida requirements.txt bo‘lsa, pip-audit ham ishlaydi. Har bir tekshiruv yaxshi loyihada o‘tib, xato loyihada to‘xtashini ko‘rish uchun gitleaks o‘rnating va shu muhitda `python3 -m unittest discover -s tests -p smoke_python.py` buyrug‘ini bajaring.

Mavjud loyihani qayta boshlamang. Avval alohida nusxada yangi konfiguratsiya va skill fayllarini solishtiring. Lockfile ni yangilang va tasdiqlarni yangilashdan oldin o‘zgarishlarni tekshiring.

## Spring Boot va React

Har bir ilova uchun alohida template nusxasini yarating. Bitta nusxada faqat bitta init buyrug‘ini bajaring.

- Spring Boot API uchun `python3 tools/engine.py init MyApi api spring`. files.txt ichiga `src/main/java/example/App.java` va `src/test/java/example/AppTest.java` yozing. domain, application va adapters paketlarini ilova paketi ichiga joylang. Importlarni alohida satrda yozing. Maven JUnit testlarini bajaradi va target/ ichida JAR yaratadi.
- React web uchun `python3 tools/engine.py init MyWeb web react`. `npm install` ni bajaring va package-lock.json ni commitga qo‘shing. files.txt ichiga `src/main.tsx`, `src/components/App.tsx` va `checks/App.test.tsx` yozing. Ilovani #root ga ulang. Lokal ishga tushirish uchun `npm run dev` ishlating. Alias, plagin yoki proxy kerak bo‘lsa, loyiha ildiziga `vite.config.ts` qo‘shing. Monorepoda u `frontend/` ichida turadi.
- Next.js web uchun `python3 tools/engine.py init MySite web next`. `npm install` ni bajaring va package-lock.json ni commitga qo‘shing. files.txt ichiga `src/app/layout.tsx`, `src/app/page.tsx` va kamida bitta brauzer testini, masalan `checks/home.spec.ts` ni yozing. `src/app/orders/[id]/page.tsx` kabi yo‘llarni o‘z holicha yozing. `verify` ilovani build qiladi va o‘sha buildni kompyuteringizdagi Chrome’da 3100-portda tekshiradi. Boshqa port uchun PORT ni belgilang. NEXT_TELEMETRY_DISABLED=1 bo‘lmasa, Next.js anonim foydalanish ma’lumotini yuboradi.

Statik fayl sifatida tarqatiladigan, faqat brauzerda ishlaydigan ilova uchun [react] ni tanlang. Server rendering yoki server route kerak bo‘lsa va productionda Node ishlata olsangiz, [next] ni tanlang.

init konfiguratsiya va bo‘sh papkalar yaratadi. Keyin 4–8-qadamlarni bajaring. [Ishlaydigan misollar](tests/smoke_stacks.py) uchun `python3 -m unittest discover -s tests -p smoke_stacks.py` buyrug‘ini ishlating. Next.js testi uchun Chrome kerak. Vite React testi brauzersiz HTML tekshiradi. Java import tekshiruvi barcha bog‘liqliklarni qamramaydi.

Python API tanlansa quyidagi buyruqni ishlating.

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

6. Mas’ul inson qarorni ko‘rib chiqadi. Muqobil nega rad etildi? Oqimda xatoni qanday tiklaymiz? Qabul mezonini qanday inkor qilish mumkin? Javoblar yetarli bo‘lsa Owner o‘rniga ismingizni yozing. Terminal so‘raganda avval base, keyingi buyruqda 001 kiriting. `npm install` ni base tasdig‘idan oldin bajaring. base endi `package-lock.json`, `requirements*.txt`, `.npmrc`, `vite.config.ts` va `.mvn/` sozlamalarini ham qamraydi. Paket qo‘shilsa yoki yangilansa, base qayta tasdiqlanadi. 0.7.1 ga o‘tgan eski loyihalar ham base tasdig‘ini yangilaydi.

```sh
python3 tools/engine.py approve base Owner
python3 tools/engine.py approve 001 Owner
python3 tools/engine.py ready
```

7. PASS ready dan so‘ng test va kod yozing. Python yoki JavaScript API uchun src/domain biznes qoidalari, src/application jarayonlar, src/adapters tashqi ulanishlar uchun. Domain yuqori qatlamlarni, application esa adapterni import qilmaydi. CLI va web uchun src yetarli. Python testlari checks/test_*.py, Node testlari checks/*.test.mjs ichida bo‘ladi. JS kodini .mjs formatida saqlang.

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

Tasdiq xeshi o‘zgarishni aniqlaydi. U imzo emas. Fayl yozishni to‘sish, shaxsni tekshirish va merge himoyasi uchun hostingda alohida review va required checks kerak. Validator matn mazmunini baholamaydi. Python AST va JS import andozasi oddiy bog‘liqliklarni tekshiradi. Dinamik importlar va barcha aliaslar qamralmaydi. [react] va [javascript] web profillarida brauzer testi yo‘q.

## Standartni rivojlantirish

[Reja](ROADMAP.md) da yangi ID oching. Avval buzilgan misol, keyin qoida, mos skill va tekshiruv qo‘shing. profiles/ tur va vositalarni, catalog/ skill manbasini, tools/engine.py tekshiruvlarni, templates/ hujjat sarlavhalarini saqlaydi. Yangi til uchun alohida tekshiruvchi va CI muhiti kerak. [Skill katalogi](SKILLS.md) va [agent tartibi](AGENTS.md) ni yangilang. Yangi loyiha vazifalarini ROADMAP.md da alohida P-prefiks bilan yuriting.
