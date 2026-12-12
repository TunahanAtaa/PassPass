# PassPass — Modern, Security-Focused & Self-Hosted Password Manager 🔐

<div align="center">

![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg?style=for-the-badge&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB.svg?style=for-the-badge&logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-6.0-3178C6.svg?style=for-the-badge&logo=typescript&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12%2B%20%7C%203.14-3776AB.svg?style=for-the-badge&logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1.svg?style=for-the-badge&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED.svg?style=for-the-badge&logo=docker&logoColor=white)
![Argon2id](https://img.shields.io/badge/KDF-Argon2id-critical.svg?style=for-the-badge)
![AES-256-GCM](https://img.shields.io/badge/Cipher-AES--256--GCM-success.svg?style=for-the-badge)
![Tests](https://img.shields.io/badge/Tests-229%20Automated-brightgreen.svg?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-blue.svg?style=for-the-badge)

<p align="center">
  <b>Güvenlik odaklı, modern, hafif ve bağımsız barındırılabilir (self-hosted) kişisel şifre yöneticisi.</b>
  <br />
  Master password ve kasa şifreleme anahtarları veritabanında asla kalıcı olarak saklanmaz.
</p>

[Özellikler](#-öne-çıkan-özellikler) •
[Güvenlik Mimarisi](#-güvenlik--kriptografi-mimarisi) •
[Tehdit Modeli & Kısıtlamalar](#-tehdit-modeli-ve-kısıtlamalar-threat-model--limitations) •
[Teknoloji Stack'i](#️-teknoloji-stacki) •
[Hızlı Başlangıç](#-hızlı-başlangıç--kurulum) •
[API Referansı](#-api-referansı) •
[Testler](#-test--doğrulama)

</div>

---

## 🌟 Öne Çıkan Özellikler

- 🛡️ **Sunucu Taraflı Şifreleme (zero-knowledge değildir)**: Master password ve kasa şifreleme anahtarı (`vault_key`) veritabanında **asla** saklanmaz; anahtar yalnızca kullanıcı oturumu süresince sunucu RAM'inde tutulur. Ancak anahtar türetme ve şifre çözme **sunucuda** yapılır; ayrıntılar için [Mimari Hakkında Dürüst Not](#️-mimari-hakkında-dürüst-not-zero-knowledge-değildir) bölümüne bakın.
- 🔑 **Argon2id KDF**: Kullanıcıya özel 16 baytlık rastgele salt ile GPU/ASIC tabanlı kaba kuvvet (brute-force) saldırılarının hesaplama ve bellek maliyetini ciddi ölçüde artırır (`m=64MB, t=3, p=4`).
- 🔒 **AES-256-GCM Kimlik Doğrulamalı Şifreleme**: Her kayıt için benzersiz 12 baytlık rastgele Nonce ve 16 baytlık Auth Tag ile kriptografik bütünlük doğrulaması (integrity authentication) sağlar.
- ⏱️ **İzole Kasa Oturumu (`vault_token`)**: `vault_key` sunucu tarafındaki thread-safe in-memory oturum deposunda tutulur; istemciye yalnızca kısa ömürlü, opak UUID `vault_token` iletilir. Çıkış yapıldığında (`POST /auth/logout`) kasa oturumu sunucuda iptal edilir ve anahtar baytları bellekte sıfırlanır.
- 🎲 **Kriptografik Güvenli Şifre Üretici**: Web Crypto API (`window.crypto.getRandomValues`) tabanlı, özelleştirilebilir uzunluk ve karakter setli güçlü şifre üretimi.
- 📊 **Gerçek Zamanlı Şifre Gücü Ölçer**: Entropi ve karakter dağılımı analizine dayalı anlık güç göstergesi.
- 📋 **Tek Tıkla Pano Kopyalama**: Hassas bilgilerin hızlı ve güvenli kopyalanması.
- 🎨 **Modern Glassmorphism UI**: Vanilla CSS ile hazırlanmış, sıfır harici CSS framework bağımlılığına sahip, karanlık mod odaklı ve responsive kullanıcı arayüzü.
- 🩺 **Canlı Sağlık & Durum Kontrolü**: Veritabanı ve servis durumunu anlık izleyen `/api/v1/health` uç noktası ve arayüz indikatörü.
- 🚦 **Giriş Denemesi Sınırlama**: `/auth/login` ve `/auth/register` uç noktaları IP başına hız sınırına tabidir (varsayılan dakikada 5, `slowapi`). Her giriş iki Argon2id (~64 MB) hesaplaması yaptığından bu, kaba kuvvet ve kaynak tüketme saldırılarını yavaşlatır.
- ⏲️ **Kullanıcı Sayımına Karşı Zamanlama Eşitleme**: Kayıtlı olmayan bir e-posta ile giriş denendiğinde de sahte bir Argon2id hash'ine karşı doğrulama çalıştırılır; böylece yanıt süresi bir e-postanın kayıtlı olup olmadığını ele vermez.
- 🧪 **229 Adet Otomatik Test**: 136 adet Pytest backend testi (birim + entegrasyon) ve 93 adet Vitest/RTL frontend testi ile doğrulanmış kararlı mimari.

---

## 🔒 Güvenlik & Kriptografi Mimarisi

PassPass, şifre kasasını korumak için sektör standardı modern kriptografik protokolleri katmanlı bir yapıda uygular:

### Kriptografik Akış Şeması

```mermaid
flowchart TD
    subgraph Client["İstemci (Browser)"]
        MP["Master Password (Kullanıcı Girişi)"]
        GEN["Web Crypto API (Rastgele Şifre Üretici)"]
    end

    subgraph AuthPipeline["Anahtar Türetme (KDF)"]
        SALT[("User Salt (16-byte random DB'de saklanır)")]
        ARGON["Argon2id KDF\n(m=64MB, t=3, p=4)"]
        VK["256-bit Vault Key\n(Geçici Bellekte)"]
    end

    subgraph SessionManager["Oturum Yönetimi"]
        STORE[("In-Memory VaultSessionStore\n(Thread-Safe, Otomatik TTL)")]
        TOKEN["Opak vault_token (UUIDv4)"]
    end

    subgraph Cipher["Simetrik Şifreleme"]
        AES_ENC["AES-256-GCM Şifreleme\n(12-byte Nonce + 16-byte Tag)"]
        AES_DEC["AES-256-GCM Çözme\n(Auth Tag Doğrulaması)"]
        CIPHER_DB[("PostgreSQL\nŞifreli Kasa Verisi")]
    end

    MP --> ARGON
    SALT --> ARGON
    ARGON --> VK
    VK --> STORE
    STORE --> TOKEN
    VK --> AES_ENC
    VK --> AES_DEC
    AES_ENC --> CIPHER_DB
    CIPHER_DB --> AES_DEC
```

### ⚠️ Mimari Hakkında Dürüst Not (Zero-Knowledge Değildir)

PassPass **zero-knowledge (sıfır bilgi) bir şifre yöneticisi değildir.** Bitwarden veya 1Password gibi istemci tarafında şifreleyen ürünlerden farklı olarak:

- **Master password sunucuya gider.** Giriş sırasında parola (TLS üzerinden) düz metin olarak backend'e gönderilir.
- **Anahtar sunucuda türetilir.** `vault_key`, Argon2id ile backend üzerinde hesaplanır ve oturum süresince sunucu belleğinde tutulur.
- **Şifreleme ve şifre çözme sunucuda yapılır.** Tarayıcıya kayıtların çözülmüş hâli gönderilir.
- **Sonuç:** Sunucu ele geçirilirse (root erişimi, bellek dökümü, kötü amaçlı kod enjeksiyonu vb.) **o anda oturumu açık olan kullanıcıların** kasa anahtarları ve verileri görülebilir; saldırgan ayrıca bu süre zarfında giriş yapan kullanıcıların master password'lerini yakalayabilir. Oturumu kapalı kullanıcıların verileri ise yalnızca veritabanından elde edilemez: anahtar DB'de bulunmaz ve her kullanıcı için Argon2id ile parolaya karşı kaba kuvvet gerektirir.

**Veritabanında neler şifreli?**

| Alan | Veritabanında |
| :--- | :--- |
| `password` | 🔒 AES-256-GCM ile şifreli |
| `notes` | 🔒 AES-256-GCM ile şifreli |
| `title` | ⚠️ **Açık metin** |
| `username` | ⚠️ **Açık metin** |
| `url` | ⚠️ **Açık metin** |

Veritabanına erişen biri şifreleri ve notları okuyamaz, ancak hangi kullanıcının hangi servislerde hangi kullanıcı adıyla hesabı olduğunu görebilir.

### Güvenlik Prensipleri Detayı

1. **Master Password KDF (Argon2id)**:
   - Formül: `vault_key = Argon2id(master_password, salt=vault_kdf_salt, memory=64MB, iterations=3, parallelism=4, length=32B)`
   - Master password hash'i (`user.hashed_password`) ile kasa anahtarı (`vault_key`) birbirinden bağımsız adımlarda ve farklı amaçlarla işlenir.
2. **Kasa Oturumu & Bellek İzolasyonu (`VaultSessionStore`)**:
   - `vault_key`, API yanıtlarında veya veritabanında asla kalıcı olarak saklanmaz.
   - Yalnızca RAM üzerinde thread-safe bir oturum deposunda, değiştirilebilir `bytearray` olarak tutulur.
   - Kullanıcı çıkış yaptığında frontend `POST /api/v1/auth/logout` çağırır; sunucu oturumu siler ve anahtar baytlarının üzerine yerinde sıfır yazar. Oturum süresi dolduğunda da aynı temizlik yapılır. Bir kullanıcı başkasının `vault_token`'ı ile onun oturumunu kapatamaz.
3. **AES-256-GCM Kimlik Doğrulamalı Şifreleme**:
   - Yalnızca `password` ve `notes` alanları şifrelenir (bkz. yukarıdaki tablo). Her kasa kaydının şifresi ve notu için ayrı, rastgele 12 bayt IV/Nonce üretilir.
   - 16 baytlık kimlik doğrulama etiketi (Auth Tag) ile veride en ufak bir bit manipülasyonu olması durumunda bütünlük doğrulaması başarısız olur ve işlem anında reddedilir.
4. **Kriptografik Rastgelelik (CSPRNG)**:
   - Arayüzdeki şifre üretici hiçbir koşulda zayıf psödo-rastgele `Math.random()` kullanmaz; doğrudan tarayıcının `window.crypto.getRandomValues` fonksiyonu ile çalışır.

---

## 🛡️ Tehdit Modeli ve Kısıtlamalar (Threat Model & Limitations)

> [!IMPORTANT]
> Güvenlik odaklı bir mimaride sınırların ve varsayımların şeffaf bir biçimde tanımlanması esastır.

- **Güvenilir Dağıtım Ortamı Varsayımı (Trusted Deployment)**: PassPass, istemci ve sunucu süreçlerinin güvenli ve güvenilir bir barındırma ortamında çalıştığını varsayar. Taşıma katmanı güvenliği (TLS 1.3 / HTTPS) zorunludur; aksi takdirde ağ dinleme (MitM) saldırılarına karşı token ve parolalar korunamayabilir.
- **Sunucu Bellek Güvenliği (Server Memory & Process Compromise)**: Şifre çözme işlemleri backend üzerinde gerçekleştirildiği için, aktif bir kullanıcı oturumu sırasında sunucu işletim sistemi düzeyinde yetkisiz kök (root) erişimi, bellek dökümü (memory dump) veya uygulama sürecinin ele geçirilmesi durumunda RAM'de bulunan `vault_key` anahtarları açığa çıkabilir. PassPass, tamamen ele geçirilmiş (fully compromised) bir işletim sistemi çekirdeğine karşı koruma iddiasında bulunmaz.
- **Python Bellek Yönetimi**: Kullanıcı çıkış yaptığında veya oturum zaman aşımına uğradığında `VaultSessionStore`, saklanan `bytearray` anahtarın üzerine yerinde sıfır yazar. Bu en iyi çaba (best-effort) bir önlemdir: KDF'nin ürettiği ilk `bytes` nesnesi ve istek sırasında şifreleme için verilen `bytes` kopyaları Python'da değiştirilemez olduğundan sıfırlanamaz; bunlar çöp toplayıcı tarafından serbest bırakılana kadar bellekte kalabilir.
- **JWT Geçerliliği**: JWT'ler durumsuzdur (stateless); çıkış sonrasında süresi dolana kadar teknik olarak geçerli kalır. Ancak tüm `/api/v1/passwords` uç noktaları (listeleme ve silme dahil) geçerli bir kasa oturumu (`X-Vault-Token`) ister ve çıkışta bu oturum silinir. Bu yüzden çıkıştan sonra JWT ile kasa kayıtları listelenemez, okunamaz, eklenemez, değiştirilemez veya silinemez (`401`); yalnızca `/auth/me` gibi kasa dışı uç noktalar JWT'nin süresi dolana kadar çalışmaya devam eder.
- **Tek Süreçli Oturum Deposu & Hız Sınırı**: Kasa oturumları ve hız sınırı sayaçları süreç belleğinde tutulur; sunucu yeniden başlatıldığında sıfırlanır ve çok süreçli/çok sunuculu dağıtımlarda paylaşılmaz.
- **Master Password Kurtarma**: Master password ve kasa anahtarı veritabanında tutulmadığından, unutulan veya kaybedilen master password'ler için sunucu tarafında bir parola sıfırlama mekanizması bulunmaz; kasanın kurtarılması matematiksel olarak mümkün değildir.

---

## 🛠️ Teknoloji Stack'i

| Katman | Teknoloji / Kütüphane | Versiyon | Görevi / Açıklama |
| :--- | :--- | :--- | :--- |
| **Frontend** | React | 19.2 | Modern SPA bileşen mimarisi |
| **Frontend** | TypeScript | 6.0 | Tip güvenli kod tabanı |
| **Frontend** | Vite | 8.2 | Ultra hızlı derleme ve HMR geliştirme sunucusu |
| **Frontend** | React Router | 7.1 | İstemci tarafı rota yönetimi & Protected Route koruması |
| **Frontend** | Vanilla CSS | CSS3 | Custom Glassmorphism UI tasarım sistemi, CSS custom properties |
| **Backend** | Python | 3.12+ / 3.14 | Modern, tip tanımlı dinamik programlama dili |
| **Backend** | FastAPI | 0.115+ | Yüksek performanslı asenkron REST API framework'ü |
| **Backend** | SQLAlchemy | 2.0+ | Modern ORM ve declarative veritabanı modellemesi |
| **Backend** | Alembic | 1.13+ | Veritabanı şema versiyonlama ve migration yönetimi |
| **Backend** | Pydantic | 2.7+ | Veri doğrulama, serileştirme ve DTO şemaları |
| **Veritabanı** | PostgreSQL | 16 Alpine | İlişkisel, ACID uyumlu veritabanı servisi |
| **Kriptografi** | Argon2-cffi & Cryptography | 23.1+ / 42.0+ | Argon2id KDF ve AES-256-GCM implementasyonları |
| **Konteyner** | Docker & Compose | v2+ | PostgreSQL için izole ve persistent yerel ortam |
| **Test** | Pytest & Vitest | 8.0+ / 4.1+ | 181 adet otomatik birim, entegrasyon ve smoke testi |

---

## 📁 Proje Dizin Yapısı

```text
passpass/
├── backend/                       # FastAPI REST API Backend Servisi
│   ├── alembic/                   # Veritabanı migration şemaları
│   │   └── versions/              # Migration versiyon dosyaları
│   ├── app/
│   │   ├── api/                   # API katmanı ve rotalar
│   │   │   ├── deps.py            # Bağımlılık enjeksiyonları (get_db, auth, vault_key)
│   │   │   └── routes/            # auth.py, passwords.py, health.py
│   │   ├── core/                  # Çekirdek kriptografi, ayarlar & oturum deposu
│   │   │   ├── config.py          # Pydantic Settings ortam değişkenleri
│   │   │   ├── encryption.py      # AES-256-GCM şifreleme ve çözme fonksiyonları
│   │   │   ├── security.py        # Password hashing & JWT işlemleri
│   │   │   ├── vault_kdf.py       # Argon2id anahtar türetme fonksiyonları
│   │   │   └── vault_session.py   # Thread-safe in-memory VaultSessionStore
│   │   ├── db/                    # Engine & SessionLocal bağlantı yapılandırması
│   │   ├── models/                # SQLAlchemy ORM modelleri (User, PasswordEntry)
│   │   ├── repositories/          # Veri erişim katmanı (UserRepository, PasswordRepository)
│   │   ├── schemas/               # Pydantic girdi/çıktı DTO modelleri
│   │   ├── services/              # İş mantığı katmanı (AuthService, PasswordService)
│   │   └── main.py                # FastAPI app başlatıcı, CORS ve middleware
│   ├── tests/                     # 136 adet Pytest birim/entegrasyon testi
│   │   └── test_e2e_smoke.py      # Canlı sunucu E2E duman testi
│   ├── .env.example               # Backend ortam şablonu
│   ├── alembic.ini                # Alembic yapılandırması
│   └── requirements.txt           # Python paket bağımlılıkları
│
├── frontend/                      # React 19 + TypeScript + Vite İstemcisi
│   ├── src/
│   │   ├── components/            # Yeniden kullanılabilir UI bileşenleri
│   │   │   ├── common/            # Navbar, Toast, Butonlar
│   │   │   └── vault/             # PasswordCard, Generator, StrengthBar, Modallar
│   │   ├── context/               # AuthContext & Session State yönetimi
│   │   ├── hooks/                 # Custom hook'lar (useAuth, useHealthCheck)
│   │   ├── layouts/               # AppLayout ve sayfa düzenleri
│   │   ├── lib/                   # Fetch tabanlı merkezi api-client
│   │   ├── pages/                 # LoginPage, RegisterPage, VaultPage
│   │   ├── services/              # auth.service.ts, password.service.ts
│   │   ├── test/                  # 93 adet Vitest & Testing Library testi
│   │   ├── types/                 # TypeScript arayüz ve tip tanımları
│   │   ├── utils/                 # password-generator, password-strength
│   │   ├── App.tsx                # Rota tanımları (Public / Protected)
│   │   ├── index.css              # Glassmorphism Design System CSS
│   │   └── main.tsx               # DOM mount entrypoint
│   ├── .env.example               # Frontend ortam şablonu
│   ├── package.json               # Node scriptleri ve paketler
│   ├── tsconfig.json              # TypeScript yapılandırması
│   └── vite.config.ts             # Vite yapılandırması
│
├── docker-compose.yml             # PostgreSQL 16 Alpine konteyneri
├── .env.example                   # Proje kök ortam değişkenleri örneği
├── .gitignore                     # Git tarafından izlenmeyecek dosyalar
├── LICENSE                        # MIT Açık Kaynak Lisansı
└── README.md                      # Proje dokümantasyonu
```

---

## 🚀 Hızlı Başlangıç & Kurulum

### Ön Gereksinimler
- **Docker** ve **Docker Compose**
- **Python 3.12+**
- **Node.js 20+** ve **npm**

---

### Adım 1: Depoyu Hazırlama & PostgreSQL Başlatma

Kök dizindeki `.env.example` dosyasını `.env` olarak kopyalayın ve Docker servisini ayağa kaldırın:

```bash
# Kök dizinde:
cp .env.example .env

# PostgreSQL veritabanını arka planda başlatın
docker compose up -d

# Konteyner durumunu kontrol edin
docker compose ps
```

> [!TIP]
> **Port Çakışması Notu**: Eğer yerel makinenizde zaten çalışan bir PostgreSQL servisi varsa (port 5432 doluysa), kök dizindeki `.env` dosyasında `POSTGRES_PORT=5433` yapabilirsiniz. Bu durumda `backend/.env` dosyasındaki `POSTGRES_PORT` değerini de `5433` olarak ayarlamayı unutmayın.

---

### Adım 2: Backend Servisini Çalıştırma

Ayrı bir terminal penceresinde backend dizinine gidin, sanal ortamı kurun ve sunucuyu başlatın:

```bash
cd backend

# Ortam değişkenlerini kopyalayın
cp .env.example .env

# Python sanal ortamı oluşturun ve aktif edin
python3 -m venv .venv
source .venv/bin/activate  # Windows için: .venv\Scripts\activate

# Bağımlılıkları yükleyin
pip install -r requirements.txt

# Veritabanı şemasını uygulayın (Alembic)
alembic upgrade head

# Geliştirme sunucusunu başlatın
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Reverse proxy (Nginx, Caddy, Traefik vb.) arkasında çalıştırma:**

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000 \
  --proxy-headers --forwarded-allow-ips=<proxy_ip>
```

> [!IMPORTANT]
> Bu seçenekler olmadan uvicorn istemci IP'si olarak proxy'nin adresini görür; böylece tüm kullanıcılar tek bir IP'den geliyormuş gibi görünür ve `/auth/login` ile `/auth/register` için aynı hız sınırını (varsayılan dakikada 5) paylaşır. `<proxy_ip>` yerine yalnızca güvendiğiniz proxy'nin adresini yazın (`*` kullanmayın; aksi hâlde herkes `X-Forwarded-For` başlığıyla IP'sini taklit ederek limiti atlatabilir). Varsayılan davranış değişmez: bu seçenekleri vermezseniz uvicorn yönlendirme başlıklarını dikkate almaz.

- 🌐 **Backend API**: [http://localhost:8000](http://localhost:8000)
- 📚 **Swagger UI Dokümantasyonu**: [http://localhost:8000/docs](http://localhost:8000/docs)
- 📖 **ReDoc Dokümantasyonu**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

### Adım 3: Frontend İstemcisini Çalıştırma

Ayrı bir terminal penceresinde frontend dizinine gidin ve Vite geliştirme sunucusunu başlatın:

```bash
cd frontend

# Ortam değişkenlerini kopyalayın
cp .env.example .env

# Bağımlılıkları yükleyin
npm install

# Geliştirme sunucusunu başlatın
npm run dev
```

- 🖥️ **Web Arayüzü**: [http://localhost:5173](http://localhost:5173)

---

## 📡 API Referansı

Tüm API uç noktaları `/api/v1` önekiyle sunulur. İnteraktif test ve şemalar için [http://localhost:8000/docs](http://localhost:8000/docs) adresini ziyaret edebilirsiniz.

### Kimlik Doğrulama (`/api/v1/auth`)

| Metot | Uç Nokta | Yetkilendirme | Açıklama |
| :--- | :--- | :---: | :--- |
| `POST` | `/api/v1/auth/register` | Yok | Yeni kullanıcı kaydı oluşturur, benzersiz KDF salt üretir. IP başına hız sınırlı. |
| `POST` | `/api/v1/auth/login` | Yok | Giriş yapar; `access_token` (JWT) ve `vault_token` döndürür. IP başına hız sınırlı (aşılırsa `429`). |
| `POST` | `/api/v1/auth/logout` | `Bearer` (+ opsiyonel `X-Vault-Token`) | Kasa oturumunu sunucuda iptal eder, anahtarı bellekte sıfırlar; `204` döner. Token başka kullanıcıya aitse yok sayılır. |
| `GET` | `/api/v1/auth/me` | `Bearer` | Aktif kullanıcının profil bilgilerini getirir. |

### Şifre Kasası (`/api/v1/passwords`)

| Metot | Uç Nokta | Yetkilendirme | Açıklama |
| :--- | :--- | :---: | :--- |
| `GET` | `/api/v1/passwords` | `Bearer` + `Vault-Token` | Kullanıcının kasa özet listesini getirir (hassas alanlar liste görünümünde dönmez). Şifre çözmez, ancak çıkış sonrası JWT ile listelemeyi engellemek için kasa oturumu ister. |
| `POST` | `/api/v1/passwords` | `Bearer` + `Vault-Token` | Yeni şifre kaydını AES-256-GCM ile şifreleyerek kasaya ekler. |
| `GET` | `/api/v1/passwords/{id}` | `Bearer` + `Vault-Token` | Belirtilen kaydı çözer (`decrypted`) ve detayları döndürür. |
| `PUT` | `/api/v1/passwords/{id}` | `Bearer` + `Vault-Token` | Mevcut kaydı günceller ve yeniden şifreler. |
| `DELETE` | `/api/v1/passwords/{id}` | `Bearer` + `Vault-Token` | Kaydı kasadan kalıcı olarak siler. Kasa oturumu ister. |

### Sistem Sağlığı (`/api/v1/health`)

| Metot | Uç Nokta | Yetkilendirme | Açıklama |
| :--- | :--- | :---: | :--- |
| `GET` | `/api/v1/health` | Yok | API ve PostgreSQL veritabanı bağlantı durumunu kontrol eder. |

---

## ⚙️ Ortam Değişkenleri (Environment Variables)

> [!WARNING]
> Aşağıdaki değerler **şablon / geliştirme placeholder** değerleridir. `POSTGRES_PASSWORD` ve `JWT_SECRET_KEY` alanları kasıtlı olarak boş bırakılmıştır.
>
> **`JWT_SECRET_KEY` zorunludur:** Boşsa, `your_jwt_secret_key_here` placeholder'ı ise veya 32 karakterden kısaysa backend açılışta hata vererek başlamaz. Üretmek için:
> ```bash
> openssl rand -hex 32
> ```

### Kök Dizin (`.env`)
```ini
POSTGRES_USER=passpass
POSTGRES_PASSWORD=
POSTGRES_DB=passpass_db
# Docker Compose host port eşlemesi: Varsayılan 5432'dir.
# Eğer host makinenizde 5432 doluysa 5433 yapın (5433:5432 eşlenir).
POSTGRES_PORT=5432
```

### Backend (`backend/.env`)
```ini
PROJECT_NAME="PassPass API"
API_V1_STR="/api/v1"
DEBUG=False
POSTGRES_SERVER=localhost
POSTGRES_PORT=5432
POSTGRES_USER=passpass
POSTGRES_PASSWORD=
POSTGRES_DB=passpass_db
CORS_ORIGINS=["http://localhost:5173","http://127.0.0.1:5173"]
# Zorunlu: `openssl rand -hex 32` çıktısını yapıştırın
JWT_SECRET_KEY=
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30
# Hız sınırı (login/register, IP başına)
RATE_LIMIT_ENABLED=true
AUTH_RATE_LIMIT=5/minute
```

> [!TIP]
> **Port Uyumu**: Kök dizindeki Docker Compose'da `POSTGRES_PORT=5433` kullandıysanız, `backend/.env` dosyasında da `POSTGRES_PORT=5433` olarak ayarlamalısınız (FastAPI host makineden 5433 portuna bağlanır).

### Frontend (`frontend/.env`)
```ini
VITE_API_BASE_URL=http://localhost:8000
```


---

## 🧪 Test & Doğrulama

Uygulama genelinde toplam **229 adet otomatik test** bulunmaktadır (136 backend + 93 frontend).

> Test paketi `tests/conftest.py` içinde kendi test `JWT_SECRET_KEY` değerini ayarlar ve hız sınırını kapatır (hız sınırı testleri limiter'ı geçici olarak yeniden açar); yerel `.env` dosyanızdaki secret'a ihtiyaç duymaz.

### Backend Testleri (Pytest & E2E Smoke)

```bash
cd backend
source .venv/bin/activate

# 136 adet backend birim, servis ve güvenlik testini çalıştırın
pytest tests/ -v

# Canlı backend çalışırken uçtan uca smoke testini çalıştırın
python tests/test_e2e_smoke.py
```

### Frontend Testleri, Lint ve Derleme (Vitest, TSC, Oxlint)

```bash
cd frontend

# 93 adet Vitest bileşen, yardımcı fonksiyon ve entegrasyon testini çalıştırın
npm test

# Oxlint ile statik kod kalitesi analizi yapın
npm run lint

# TypeScript tip denetimi ve production build testi
npm run build
```

---

## 🛡️ Güvenlik Tavsiyeleri & Production Notları

1. **HTTPS / TLS Zorunluluğu**: Production ortamında tüm istemci-sunucu trafiği mutlaka TLS 1.3 / HTTPS üzerinden geçmelidir.
2. **Güçlü Master Password**: Master password hiçbir yerde saklanmadığı için unutulması durumunda kasa kurtarılamaz.
3. **Gizli Anahtarların Değiştirilmesi**: `JWT_SECRET_KEY` için `openssl rand -hex 32` (64 hex karakter) kullanın; backend boş, placeholder veya 32 karakterden kısa bir secret ile başlamaz. PostgreSQL parolasını da güçlü, rastgele bir değerle değiştirin.
4. **CORS Kısıtlaması**: `CORS_ORIGINS` alanını yalnızca uygulamanın canlıda yayınlandığı domain ile sınırlandırın.
5. **DEBUG Kapalı**: `DEBUG` varsayılan olarak `False`'tur; production'da açmayın.
6. **Ters Vekil (Reverse Proxy) Arkasında Hız Sınırı**: Hız sınırı istemci IP'sine göre çalışır. Backend bir proxy arkasındaysa gerçek istemci IP'sinin iletildiğinden emin olun (uvicorn `--proxy-headers --forwarded-allow-ips=<proxy_ip>`; bkz. [Backend kurulumu](#-hızlı-başlangıç--kurulum)), aksi hâlde tüm kullanıcılar tek IP gibi görünür ve aynı limiti paylaşır.

---

## 📄 Lisans

Bu proje [MIT Lisansı](LICENSE) kapsamında lisanslanmıştır. Kişisel veya akademik amaçlarla özgürce incelenebilir, kullanılabilir ve geliştirilebilir.
