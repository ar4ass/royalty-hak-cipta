# RoyaltyChain – Sistem Manajemen Royalti Hak Cipta Musik

RoyaltyChain adalah prototipe DApp berbasis blockchain Ethereum untuk mencatat data lagu sebagai NFT (ERC-721) serta mengelola penyetoran dan pembagian royalti musik secara transparan melalui smart contract. Project ini mendukung jaringan **Ethereum Sepolia Testnet** maupun **Hardhat Local**, serta dilengkapi antarmuka **Streamlit DApp (Web3.py)**, **Frontend Web (HTML/CSS/JS + Ethers.js v6)**, pengujian keamanan, dan analisis statis.

> **Status project:** distribusi royalti pada versi saat ini dipicu secara manual oleh akun **Label** melalui tombol **Distribusikan**. Otomatisasi distribusi berkala (scheduler) belum diimplementasikan.

## Fitur

- **Registrasi lagu & Tokenisasi NFT (ERC-721):** menyimpan ID lagu, judul, nama pencipta, dan alamat wallet pencipta sekaligus mencetak NFT standar ERC-721 (`Royalty Hak Cipta` / `RHC`).
- **Pengaturan pihak terkait:** menetapkan nama dan alamat wallet artis, label, serta platform streaming.
- **Aktivasi streaming:** mengubah status lagu menjadi streaming aktif.
- **Penyetoran royalti:** wallet yang ditetapkan sebagai **Platform** dapat menyetorkan ETH ke saldo royalti lagu.
- **Distribusi royalti otomatis berbasis persentase:** wallet **Label** mendistribusikan saldo royalti ke pencipta (50%), artis (30%), dan label (20%) menggunakan pola **Checks-Effects-Interactions (CEI)** dan **ReentrancyGuard**.
- **Dashboard & riwayat aktivitas:** menampilkan daftar lagu, status, saldo royalti, pihak terkait, total royalti terdistribusi, dan riwayat aktivitas on-chain.
- **Streamlit DApp + Inspektor On-Chain:** membaca data kontrak dari Sepolia melalui `Web3.py`, terintegrasi dengan MetaMask, serta menyediakan pemeriksa **Transaction Receipt** dan log **Event Transfer NFT (ERC-721)**.

## Teknologi yang digunakan

- **Solidity `0.8.28` (`cancun`)** – bahasa pemrograman smart contract.
- **Hardhat** – kompilasi, pengujian, deployment, dan node blockchain lokal.
- **OpenZeppelin Contracts v5 (`ERC721`, `ReentrancyGuard`, `Ownable`)** – standar NFT, proteksi reentrancy, dan kontrol kepemilikan kontrak.
- **Ethereum Sepolia Testnet** – jaringan testnet publik (Chain ID `11155111`).
- **Streamlit & Web3.py** – antarmuka DApp Python sekaligus pembacaan data/event on-chain dari sisi server.
- **Ethers.js v6 & MetaMask** – koneksi wallet dan penandatanganan transaksi dari browser.
- **HTML, CSS, JavaScript** – antarmuka frontend web statis.
- **Slither & SMTChecker** – analisis keamanan statis smart contract.

## Struktur folder

```text
royalty-hak-cipta/
├── .devcontainer/
│   └── devcontainer.json
├── contracts/
│   ├── RoyaltyHakCipta.sol
│   └── attackRoyalty.sol
├── scripts/
│   ├── deploy.js
│   └── interaksi.js
├── test/
│   ├── RoyaltyHakCipta.test.js
│   ├── tes2Royalty.js
│   └── audit-kelompok.js
├── frontend/
│   ├── index.html
│   ├── style.css
│   ├── app.js
│   └── contract.js
├── streamlit-app/
│   ├── app.py
│   ├── requirements.txt
│   ├── .streamlit/
│   │   └── secrets.toml.example
│   └── contracts/
│       └── RoyaltyHakCipta.json
├── hasil_slither.txt
├── hasil_smtchecker.txt
├── hardhat.config.js
├── package.json
└── README.md
```

## Persyaratan

1. **Node.js** dan **npm** (untuk Hardhat & pengujian smart contract).
2. **Python 3.10+** dan **pip** (untuk menjalankan Streamlit DApp).
3. **Git**.
4. **MetaMask** pada browser (dengan saldo **Sepolia ETH** untuk pengujian di testnet).
5. **Visual Studio Code** (opsional: ekstensi **Live Server** untuk frontend statis).

## Instalasi & Menjalankan Project

### 1. Clone repository & install dependency Node.js

```bash
git clone https://github.com/ar4ass/royalty-hak-cipta.git
cd royalty-hak-cipta
npm install
```

### 2. Compile smart contract

```bash
npx hardhat compile
```

Hasil kompilasi (ABI dan bytecode) akan dibuat di folder `artifacts/`.

### 3. Deploy smart contract

#### Opsi A – Deploy ke Ethereum Sepolia Testnet

Buat file `.env` di root project:

```env
SEPOLIA_RPC_URL=https://eth-sepolia.g.alchemy.com/v2/API_KEY_ANDA
DEPLOYER_PRIVATE_KEY=0xPRIVATE_KEY_WALLET_SEPOLIA_ANDA
```

Jalankan deployment ke Sepolia:

```bash
npx hardhat run scripts/deploy.js --network sepolia
```

> Alamat kontrak Sepolia yang terkonfigurasi saat ini di `frontend/contract.js`:
> `0xBF3579661a7f02D2CEff3500f5943537c2b35994`

#### Opsi B – Deploy ke Hardhat Local

Buka terminal pertama dan jalankan node lokal:

```bash
npx hardhat node
```

Buka terminal kedua lalu deploy kontrak:

```bash
npx hardhat run scripts/deploy.js --network localhost
```

*(Opsional)* Jalankan simulasi interaksi melalui CLI:

```bash
npx hardhat run scripts/interaksi.js --network localhost
```

### 4. Menjalankan Streamlit DApp (Sepolia)

1. Install dependency Python:

```bash
pip install -r streamlit-app/requirements.txt
```

2. Salin contoh konfigurasi secrets dan isi RPC Sepolia serta alamat kontrak:

```bash
cp streamlit-app/.streamlit/secrets.toml.example streamlit-app/.streamlit/secrets.toml
```

Isi file `streamlit-app/.streamlit/secrets.toml`:

```toml
SEPOLIA_RPC_URL = "https://eth-sepolia.g.alchemy.com/v2/API_KEY_ANDA"
CONTRACT_ADDRESS = "0xBF3579661a7f02D2CEff3500f5943537c2b35994"
```

3. Jalankan aplikasi Streamlit:

```bash
streamlit run streamlit-app/app.py
```

Aplikasi dapat dibuka di `http://localhost:8501`.

### 5. Menjalankan Frontend Web Statis

1. Pastikan `contractAddress` dan `contractABI` di `frontend/contract.js` sesuai dengan kontrak hasil deployment terbaru (ABI dapat diambil dari `artifacts/contracts/RoyaltyHakCipta.sol/RoyaltyHakCipta.json`).
2. Pastikan jaringan di `frontend/app.js` (`HARDHAT_CHAIN_ID`) sesuai jaringan target (default saat ini `11155111n` untuk **Sepolia**; ubah ke `31337n` jika memakai Hardhat Local).
3. Buka `frontend/index.html` menggunakan **Live Server** di VS Code, lalu klik **Hubungkan Wallet**.

### 6. Konfigurasi Jaringan di MetaMask

| Pengaturan | Sepolia Testnet (Default) | Hardhat Local |
|---|---|---|
| Network name | Sepolia | Hardhat Local |
| RPC URL | RPC Sepolia (Alchemy/Infura/dll.) | `http://127.0.0.1:8545` |
| Chain ID | `11155111` | `31337` |
| Currency symbol | `ETH` | `ETH` |

## Pengujian & Audit Keamanan

Jalankan seluruh unit test dan pengujian keamanan dengan Hardhat:

```bash
npx hardhat test
```

Cakupan file pengujian di folder `test/`:

- `test/RoyaltyHakCipta.test.js` : pengujian fungsional utama (registrasi lagu, pencetakan NFT, pengaturan pihak, aktivasi streaming, setor royalti, dan distribusi royalti).
- `test/tes2Royalty.js` : pengujian keamanan pola **Checks-Effects-Interactions (CEI)** dan **ReentrancyGuard** menggunakan kontrak simulasi serangan `contracts/attackRoyalty.sol` (`AttackerRoyalty`) pada `registerTrack` dan `distributeFunds`.
- `test/audit-kelompok.js` : pengujian verifikasi perbaikan audit keamanan kelompok (`A1/A2/E1/S3`, `D2`, `D3`, `E3`, dan `F2`).

Hasil analisis statis dan kompilasi keamanan juga tersimpan di:

- `hasil_slither.txt` – laporan analisis statis Slither.
- `hasil_smtchecker.txt` – log pemeriksaan SMTChecker saat kompilasi.

## Alur penggunaan aplikasi

1. Hubungkan MetaMask ke jaringan **Sepolia Testnet** (atau Hardhat Local jika dijalankan lokal).
2. Isi form registrasi lagu dengan ID lagu, judul lagu, nama pencipta, dan alamat wallet pencipta.
3. Klik **Daftarkan Lagu** dan konfirmasi transaksi di MetaMask.
4. Pilih lagu pada bagian **Manajemen Royalti**.
5. Tetapkan **Artis**, **Label**, dan **Platform** beserta alamat wallet masing-masing.
6. Aktifkan streaming.
7. Beralih ke akun wallet **Platform**, lalu setorkan sejumlah ETH sebagai royalti.
8. Beralih ke akun wallet **Label**, lalu klik **Distribusikan**.
9. Periksa saldo, hasil pembagian, status, riwayat aktivitas, serta receipt/event Transfer NFT (pada Streamlit DApp).

## Aturan pembagian royalti

Smart contract membagi saldo royalti dengan komposisi berikut:

| Penerima | Persentase |
|---|---:|
| Pencipta | 50% |
| Artis | 30% |
| Label | 20% (termasuk sisa pembulatan wei) |
| **Total** | **100%** |

Contoh: jika saldo yang didistribusikan sebesar `1 ETH`, pencipta menerima `0.5 ETH`, artis menerima `0.3 ETH`, dan label menerima `0.2 ETH`.

## Status lagu

| Nilai enum | Status di aplikasi | Keterangan |
|---:|---|---|
| 0 | Terdaftar (`REGISTERED`) | Lagu berhasil didaftarkan dan NFT dicetak. |
| 1 | Streaming aktif (`STREAMING_ACTIVE`) | Streaming lagu telah diaktifkan. |
| 2 | Royalti terkumpul (`ROYALTY_COLLECTED`) | Royalti telah disetorkan ke kontrak oleh platform. |
| 3 | Terdistribusi (`DISTRIBUTED`) | Saldo royalti telah dibagikan oleh label. |

## Catatan penting & batasan versi saat ini

- ETH pada jaringan Sepolia dan Hardhat Local merupakan ETH pengujian, bukan aset bernilai riil.
- NFT saat registrasi dicetak langsung kepada alamat pencipta (`_pencipta`) melalui `_safeMint(_pencipta, id)`.
- `registerTrack` dan `distributeFunds` menerapkan pola **CEI** dan modifier `nonReentrant`.
- Hak akses dibatasi melalui modifier `onlyTrackOwner` (`setArtist`, `setLabel`, `setPlatform`, `activateStreaming`), `onlyPlatform` (`addRoyalty`), dan `onlyLabel` (`distributeFunds`), disertai penguncian perubahan pihak terkait setelah status meninggalkan `REGISTERED`.
- Distribusi royalti masih dipicu secara manual oleh akun **Label**; penjadwalan otomatis belum tersedia.
- Riwayat aktivitas dicatat pada array struct `History` (dilengkapi fungsi paginasi `getHistoryCount()` dan `getHistoryPaginated()`), sekaligus memancarkan event standar ERC-721 `Transfer` dan lima *custom event* terindeks (`TrackRegistered`, `ParticipantUpdated`, `StreamingActivated`, `RoyaltyAdded`, dan `RoyaltyDistributed`).
- Project ini merupakan prototipe pembelajaran yang seluruh temuan audit keamanannya (`A1/A2/E1/S3`, `D2`, `D3`, `E3`, `F2`) telah diperbaiki dan diverifikasi melalui 13 skenario pengujian Hardhat.

## Keamanan

- **Jangan pernah mengunggah seed phrase, private key, atau API key ke GitHub.**
- Pastikan `.env` dan `**/.streamlit/secrets.toml` tetap tercantum di `.gitignore` dan tidak ikut ter-commit.
- Private key bawaan Hardhat hanya untuk pengujian lokal dan tidak boleh digunakan untuk menyimpan aset sungguhan.

## Kontribusi

Anggota tim dapat melakukan clone/fork repository, membuat branch terpisah untuk setiap perubahan, menjalankan `npx hardhat test` sebelum mengajukan Pull Request, dan memastikan tidak ada file rahasia yang ter-commit.

## Tim Pengembang 

- **Lutfiyah** (`2530801060`) – Smart Contract
- **Ahmad Ardisela** (`2530801065`) – Integrasi Web3 & Deployment Cloud
- **Ananda Rasya Moppang Doli Harahap** (`2530801072`) – Frontend

## Tautan Deployment Online

- **Aplikasi Streamlit (Sepolia):** https://royalty-hak-cipta-7crb.streamlit.app/
- **Kontrak Sepolia:** `0xBF3579661a7f02D2CEff3500f5943537c2b35994`
- **Sepolia Etherscan:** https://sepolia.etherscan.io/address/0xBF3579661a7f02D2CEff3500f5943537c2b35994

## Lisensi

Smart contract menggunakan lisensi `MIT` (sesuai SPDX header pada file Solidity). Tambahkan file `LICENSE` di root repository apabila project akan didistribusikan secara publik dengan ketentuan lisensi penuh.
