import json
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
from web3 import Web3

SEPOLIA_CHAIN_ID = 11155111
MAX_TRACK_SCAN = 200

st.set_page_config(
    page_title="RoyaltyChain - Manajemen Royalti Musik (Sepolia)",
    page_icon="🎵",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Hilangkan padding/chrome bawaan Streamlit agar desain RoyaltyChain tampil penuh
st.markdown(
    """
    <style>
      #MainMenu, footer, header[data-testid="stHeader"] { visibility: hidden; height: 0; }
      .stApp { background-color: #100d2b; color: #eee9dd; }
      .block-container { padding: 0 !important; max-width: 100% !important; }
      section[data-testid="stSidebar"] { background-color: #0a0820; }
      div[data-testid="stCustomComponentV1"] iframe,
      iframe[title="streamlit_components_v1.html"],
      iframe {
        display: block;
        border: none !important;
        width: 100% !important;
        height: calc(100vh - 64px) !important;
      }
      .stExpander {
        background: #1a1640;
        border: 1px solid rgba(238, 233, 221, 0.12);
        border-radius: 14px;
        margin: 8px 6% 16px 6%;
      }
      .stExpander summary { color: #eee9dd !important; font-weight: 600; }
    </style>
    """,
    unsafe_allow_html=True,
)

# =========================
# 1. KONEKSI WEB3.PY (SEPOLIA)
# =========================
if "SEPOLIA_RPC_URL" not in st.secrets or "CONTRACT_ADDRESS" not in st.secrets:
    st.error(
        "Konfigurasi `SEPOLIA_RPC_URL` atau `CONTRACT_ADDRESS` belum ditemukan di "
        "`.streamlit/secrets.toml` atau menu Secrets Streamlit Community Cloud."
    )
    st.stop()

rpc_url = st.secrets["SEPOLIA_RPC_URL"]
raw_contract_address = st.secrets["CONTRACT_ADDRESS"]


@st.cache_resource
def get_web3(url: str) -> Web3:
    return Web3(Web3.HTTPProvider(url))


w3 = get_web3(rpc_url)

if not w3.is_connected():
    st.error("RPC tidak terhubung. Periksa `SEPOLIA_RPC_URL` dan koneksi internet.")
    st.stop()

try:
    chain_id = w3.eth.chain_id
except Exception as exc:
    st.error(f"Gagal membaca Chain ID dari RPC: {exc}")
    st.stop()

if chain_id != SEPOLIA_CHAIN_ID:
    st.error(f"RPC bukan Sepolia! Chain ID terdeteksi: {chain_id} (seharusnya {SEPOLIA_CHAIN_ID}).")
    st.stop()

# =========================
# 2. LOAD ABI & KONTRAK (WEB3.PY)
# =========================
base_dir = Path(__file__).parent
abi_path = base_dir / "contracts" / "RoyaltyHakCipta.json"
if not abi_path.exists():
    st.error(f"File ABI tidak ditemukan di `{abi_path}`.")
    st.stop()

with abi_path.open("r", encoding="utf-8") as f:
    artifact = json.load(f)

abi = artifact["abi"]
contract_address = Web3.to_checksum_address(raw_contract_address)
contract = w3.eth.contract(address=contract_address, abi=abi)


# =========================
# 3. BACA DATA AWAL VIA WEB3.PY (SERVER-SIDE)
# =========================
def load_initial_tracks_web3():
    """Membaca daftar lagu, pihak terkait, distribusi, dan riwayat dari Sepolia via Web3.py."""
    items = []
    for track_id in range(1, MAX_TRACK_SCAN + 1):
        try:
            contract.functions.ownerOf(track_id).call()
        except Exception:
            break

        info = contract.functions.getTrackInfo(track_id).call()
        creator = contract.functions.getCreatorInfo(track_id).call()
        artist = contract.functions.getArtistInfo(track_id).call()
        label = contract.functions.getLabelInfo(track_id).call()
        platform = contract.functions.getPlatformInfo(track_id).call()
        dist = contract.functions.getDistributedRoyalty(track_id).call()
        history = contract.functions.getHistory(track_id).call()

        items.append(
            {
                "id": str(track_id),
                "trackId": str(info[0]),
                "songId": info[1],
                "judul": info[2],
                "royaltyPerPlay": str(info[3]),
                "saldo": str(info[4]),
                "status": int(info[5]),
                "timestamp": int(info[6]),
                "distPencipta": str(dist[0]),
                "distArtis": str(dist[1]),
                "distLabel": str(dist[2]),
                "people": {
                    "creator": [creator[0], creator[1]],
                    "artist": [artist[0], artist[1]],
                    "label": [label[0], label[1]],
                    "platform": [platform[0], platform[1]],
                },
                "history": [
                    {"aktivitas": h[0], "timestamp": int(h[1]), "pelaku": h[2]} for h in history
                ],
            }
        )
    return items


try:
    latest_block = w3.eth.block_number
except Exception:
    latest_block = 0

try:
    initial_tracks = load_initial_tracks_web3()
except Exception:
    initial_tracks = []

# =========================
# 4. RENDER DESAIN ROYALTYCHAIN + METAMASK (SEPOLIA)
# =========================
abi_json = json.dumps(abi)
initial_tracks_json = json.dumps(initial_tracks)

# Load CSS dari frontend/style.css jika tersedia di repo, jika tidak gunakan salinan inline
style_css_path = base_dir.parent / "frontend" / "style.css"
if style_css_path.exists():
    custom_css = style_css_path.read_text(encoding="utf-8")
else:
    custom_css = ""

html_app = f"""<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>RoyaltyChain - Manajemen Royalti Musik</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700;12..96,800&family=Hanken+Grotesk:wght@400;500;600&display=swap" rel="stylesheet">
    <style>
{custom_css}
      .net-banner {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        flex-wrap: wrap;
        padding: 10px 6%;
        background: rgba(217, 169, 78, 0.12);
        border-bottom: 1px solid rgba(217, 169, 78, 0.35);
        font-size: 13px;
        color: var(--bone);
      }}
      .net-banner code {{
        font-family: var(--font-mono);
        color: var(--brass);
        font-size: 12px;
      }}
      .net-banner a {{
        color: var(--mint);
        text-decoration: underline;
        text-underline-offset: 3px;
      }}
      .wallet-actions {{
        display: flex;
        align-items: center;
        gap: 8px;
      }}
      .switch-btn {{
        display: none;
        background: rgba(217, 169, 78, 0.18);
        color: var(--brass);
        border: 1px solid var(--brass);
        border-radius: 999px;
        padding: 9px 14px;
        font-size: 13px;
        font-weight: 600;
      }}
      .switch-btn:hover {{ background: rgba(217, 169, 78, 0.3); }}
      .toast a {{ color: var(--mint); text-decoration: underline; }}
    </style>
</head>
<body>

    <!-- Info kontrak Sepolia (dibaca oleh Web3.py) -->
    <div class="net-banner">
        <span>
            Sepolia Testnet (Chain ID <b>{chain_id}</b> · Block <b>#{latest_block:,}</b>) ·
            Kontrak: <code>{contract_address}</code>
        </span>
        <a href="https://sepolia.etherscan.io/address/{contract_address}" target="_blank" rel="noopener">
            Lihat di Sepolia Etherscan ↗
        </a>
    </div>

    <!-- Navigasi -->
    <header class="topbar">
        <a class="logo" href="#dashboard" aria-label="RoyaltyChain, ke beranda">
            <svg class="logo-mark" viewBox="0 0 32 32" aria-hidden="true">
                <circle cx="16" cy="16" r="14" fill="none" stroke="currentColor" stroke-width="2"/>
                <circle cx="16" cy="16" r="8" fill="none" stroke="currentColor" stroke-width="1" opacity=".5"/>
                <circle cx="16" cy="16" r="3" fill="var(--brass)"/>
            </svg>
            <span>Royalty<b>Chain</b></span>
        </a>

        <nav aria-label="Navigasi utama">
            <a href="#dashboard">Dashboard</a>
            <a href="#registrasi">Registrasi Lagu</a>
            <a href="#royalti">Manajemen Royalti</a>
            <a href="#riwayat">Riwayat</a>
        </nav>

        <div class="wallet-actions">
            <button id="btnSwitchSepolia" class="switch-btn" type="button">Pindah ke Sepolia</button>
            <button id="connectWallet" class="wallet-btn" type="button">
                <span class="dot" aria-hidden="true"></span>
                <span id="walletLabel">Hubungkan Wallet</span>
            </button>
        </div>
    </header>

    <main>

        <!-- Dashboard -->
        <section id="dashboard" class="hero">
            <div class="hero-copy">
                <h1>Setiap putaran lagu tercatat, dan setiap pihak menerima bagiannya.</h1>
                <p class="lead">
                    Daftarkan lagu sebagai NFT, tetapkan artis, label, dan platform,
                    lalu bagikan royalti langsung dari smart contract di jaringan Sepolia.
                </p>
                <div class="hero-actions">
                    <a class="btn btn-primary" href="#registrasi">Daftarkan lagu</a>
                    <a class="btn btn-ghost" href="#royalti">Kelola royalti</a>
                </div>
            </div>

            <!-- Piringan hitam -->
            <figure class="record-wrap">
                <svg id="recordSvg" class="record" viewBox="0 0 400 400" role="img"
                     aria-labelledby="recordTitle recordDesc">
                    <title id="recordTitle">Pembagian royalti lagu terpilih</title>
                    <desc id="recordDesc">Cincin berwarna pada piringan hitam menunjukkan porsi royalti pencipta, artis, dan label.</desc>

                    <g class="record-disc">
                        <circle cx="200" cy="200" r="190" fill="var(--vinyl)"/>
                        <circle cx="200" cy="200" r="176" fill="none" stroke="var(--groove)" stroke-width="1"/>
                        <circle cx="200" cy="200" r="164" fill="none" stroke="var(--groove)" stroke-width="1"/>
                        <circle cx="200" cy="200" r="152" fill="none" stroke="var(--groove)" stroke-width="1"/>
                        <circle cx="200" cy="200" r="116" fill="none" stroke="var(--groove)" stroke-width="1"/>
                        <circle cx="200" cy="200" r="104" fill="none" stroke="var(--groove)" stroke-width="1"/>
                        <circle cx="200" cy="200" r="92" fill="none" stroke="var(--groove)" stroke-width="1"/>

                        <g transform="rotate(-90 200 200)" fill="none" stroke-width="14">
                            <circle id="segPencipta" cx="200" cy="200" r="134" stroke="var(--brass)" stroke-dasharray="0 1000"/>
                            <circle id="segArtis"    cx="200" cy="200" r="134" stroke="var(--mint)"  stroke-dasharray="0 1000"/>
                            <circle id="segLabel"    cx="200" cy="200" r="134" stroke="var(--lilac)" stroke-dasharray="0 1000"/>
                        </g>
                    </g>

                    <circle cx="200" cy="200" r="70" fill="var(--shellac)"/>
                    <circle cx="200" cy="200" r="70" fill="none" stroke="var(--brass)" stroke-width="1" opacity=".5"/>
                    <circle cx="200" cy="200" r="5" fill="var(--ink)"/>
                </svg>

                <div class="record-label">
                    <span id="recordTrack">Belum ada lagu dipilih</span>
                    <small id="recordStatus">Pilih lagu di Manajemen Royalti</small>
                </div>

                <figcaption class="split-legend">
                    <span><i class="sw sw-pencipta"></i>Pencipta <b id="legPencipta">-</b></span>
                    <span><i class="sw sw-artis"></i>Artis <b id="legArtis">-</b></span>
                    <span><i class="sw sw-label"></i>Label <b id="legLabel">-</b></span>
                </figcaption>
            </figure>
        </section>

        <!-- Ringkasan -->
        <section class="ledger" aria-label="Ringkasan">
            <div class="ledger-item">
                <span class="ledger-label">Total lagu</span>
                <strong id="totalLagu">0</strong>
            </div>
            <div class="ledger-item">
                <span class="ledger-label">Total royalti</span>
                <strong id="totalRoyalti">0 ETH</strong>
            </div>
            <div class="ledger-item">
                <span class="ledger-label">Status blockchain</span>
                <strong id="statusBlockchain" class="is-on">Terhubung (RPC)</strong>
            </div>
            <div class="ledger-item">
                <span class="ledger-label">Jaringan</span>
                <strong id="networkName">Sepolia</strong>
            </div>
        </section>

        <!-- Registrasi Lagu -->
        <section id="registrasi" class="block">
            <div class="block-head">
                <h2>Registrasi Lagu</h2>
                <p>Setiap lagu yang didaftarkan menjadi satu NFT milik pencipta.</p>
            </div>

            <div class="split">
                <form id="formRegistrasi" class="panel" novalidate>
                    <label for="songId">ID Lagu</label>
                    <input type="text" id="songId" placeholder="Contoh: MUS-2026-001" autocomplete="off" required>

                    <label for="judulLagu">Judul Lagu</label>
                    <input type="text" id="judulLagu" placeholder="Masukkan judul lagu" autocomplete="off" required>

                    <label for="namaPencipta">Nama Pencipta</label>
                    <input type="text" id="namaPencipta" placeholder="Masukkan nama pencipta" autocomplete="off" required>

                    <label for="alamatPencipta">Alamat Wallet Pencipta</label>
                    <input type="text" id="alamatPencipta" class="mono" placeholder="0x..." autocomplete="off" spellcheck="false" required>
                    <button type="button" id="useMyWallet" class="link-btn">Gunakan wallet saya</button>

                    <button type="submit" class="btn btn-primary btn-block" id="btnRegistrasi">Daftarkan Lagu</button>
                </form>

                <ol class="lifecycle" aria-label="Alur satu lagu">
                    <li>
                        <b>Daftarkan lagu</b>
                        <span>Pencipta mencatat lagu dan menerima NFT sebagai bukti kepemilikan.</span>
                    </li>
                    <li>
                        <b>Tetapkan pihak terkait</b>
                        <span>Artis, label, dan platform ditambahkan ke lagu.</span>
                    </li>
                    <li>
                        <b>Aktifkan streaming</b>
                        <span>Lagu mulai dapat menerima royalti.</span>
                    </li>
                    <li>
                        <b>Masukkan royalti</b>
                        <span>Dana ETH disetor ke saldo royalti lagu oleh wallet Platform.</span>
                    </li>
                    <li>
                        <b>Distribusikan dana</b>
                        <span>Kontrak membagi saldo (50% / 30% / 20%) saat dipanggil wallet Label.</span>
                    </li>
                </ol>
            </div>
        </section>

        <!-- Manajemen Royalti -->
        <section id="royalti" class="block">
            <div class="block-head">
                <h2>Manajemen Royalti</h2>
                <p>Pilih lagu, lalu atur pihak terkait, setor royalti, dan distribusikan.</p>
                <button type="button" id="btnRefresh" class="btn btn-ghost btn-sm">Muat ulang</button>
            </div>

            <div class="manage">
                <aside class="track-list panel" aria-label="Daftar lagu">
                    <ul id="trackList">
                        <li class="empty">Memuat daftar lagu...</li>
                    </ul>
                </aside>

                <div id="trackDetail" class="track-detail panel">
                    <div class="empty">
                        Pilih satu lagu dari daftar untuk mengelola royaltinya.
                    </div>
                </div>
            </div>
        </section>

        <!-- Riwayat -->
        <section id="riwayat" class="block">
            <div class="block-head">
                <h2>Riwayat Aktivitas</h2>
                <p id="historySubtitle">Semua aktivitas tercatat permanen di blockchain.</p>
            </div>

            <div class="panel">
                <ol id="historyList" class="timeline">
                    <li class="empty">Pilih lagu untuk melihat riwayat transaksinya.</li>
                </ol>
            </div>
        </section>

    </main>

    <footer>
        <p>RoyaltyChain - Sistem Royalti Hak Cipta Musik · Deployed on Ethereum Sepolia</p>
    </footer>

    <div id="toasts" class="toasts" role="status" aria-live="polite"></div>

    <script src="https://cdn.jsdelivr.net/npm/ethers@6.13.5/dist/ethers.umd.min.js"></script>
    <script>
      const contractAddress = "{contract_address}";
      const contractABI = {abi_json};
      const INITIAL_TRACKS = {initial_tracks_json};

      let provider;
      let signer;
      let royaltyContract;
      let walletAddress = null;

      let tracks = [];
      let selectedId = null;

      const SEPOLIA_CHAIN_ID = 11155111n;
      const SEPOLIA_CHAIN_HEX = "0xaa36a7";
      const ZERO_ADDRESS = "0x0000000000000000000000000000000000000000";
      const MAX_TRACK_SCAN = 200;

      const STATUS_LABELS = [
        "Terdaftar",
        "Streaming aktif",
        "Royalti terkumpul",
        "Terdistribusi"
      ];

      const $ = (id) => document.getElementById(id);
      const connectWalletButton = $("connectWallet");
      const walletLabel = $("walletLabel");
      const statusBlockchain = $("statusBlockchain");
      const formRegistrasi = $("formRegistrasi");
      const btnSwitchSepolia = $("btnSwitchSepolia");

      function getEthereum() {{
        if (typeof window.ethereum !== "undefined") return window.ethereum;
        try {{
          if (window.parent && typeof window.parent.ethereum !== "undefined") {{
            return window.parent.ethereum;
          }}
        }} catch (e) {{}}
        return null;
      }}

      function esc(text) {{
        const div = document.createElement("div");
        div.textContent = String(text ?? "");
        return div.innerHTML;
      }}

      function shortAddr(addr) {{
        return addr.substring(0, 6) + "..." + addr.substring(addr.length - 4);
      }}

      function fmtEth(wei) {{
        const value = ethers.formatEther(BigInt(wei));
        const [whole, frac = ""] = value.split(".");
        const trimmed = frac.replace(/0+$/, "").substring(0, 6);
        return (trimmed ? whole + "." + trimmed : whole) + " ETH";
      }}

      function fmtDate(seconds) {{
        return new Date(Number(seconds) * 1000).toLocaleString("id-ID", {{
          day: "numeric",
          month: "short",
          year: "numeric",
          hour: "2-digit",
          minute: "2-digit"
        }});
      }}

      function errMsg(error) {{
        return error.shortMessage || error.reason || error.message || "Terjadi kesalahan.";
      }}

      function toast(message, type = "info", htmlMode = false) {{
        const el = document.createElement("div");
        el.className = "toast " + type;
        if (htmlMode) {{
          el.innerHTML = message;
        }} else {{
          el.textContent = message;
        }}
        $("toasts").appendChild(el);
        setTimeout(() => el.remove(), 6000);
      }}

      function statusInfo(status) {{
        const index = Number(status);
        const label = STATUS_LABELS[index] || "Status " + index;
        const cls = index === 1 ? "is-active" : index >= 2 ? "is-done" : "";
        return {{ index, label, cls }};
      }}

      async function switchToSepolia() {{
        const eth = getEthereum();
        if (!eth) {{
          toast("MetaMask belum terpasang.", "error");
          return false;
        }}
        try {{
          await eth.request({{
            method: "wallet_switchEthereumChain",
            params: [{{ chainId: SEPOLIA_CHAIN_HEX }}]
          }});
          return true;
        }} catch (err) {{
          toast("Gagal berpindah ke Sepolia: " + errMsg(err), "error");
          return false;
        }}
      }}

      btnSwitchSepolia.addEventListener("click", async () => {{
        const ok = await switchToSepolia();
        if (ok) await connectWallet();
      }});

      async function runTx(button, pendingText, successText, action) {{
        if (!royaltyContract || !signer) {{
          toast("Hubungkan wallet MetaMask terlebih dahulu.", "error");
          return false;
        }}

        const original = button ? button.textContent : "";
        if (button) {{
          button.disabled = true;
          button.textContent = pendingText;
        }}

        try {{
          const tx = await action();
          const txUrl = "https://sepolia.etherscan.io/tx/" + tx.hash;
          toast(
            'Transaksi dikirim. Menunggu konfirmasi... <a href="' + txUrl + '" target="_blank" rel="noopener">Etherscan ↗</a>',
            "info",
            true
          );
          const receipt = await tx.wait();
          toast(
            esc(successText) + ' <a href="' + txUrl + '" target="_blank" rel="noopener">Lihat Tx ↗</a>',
            "success",
            true
          );
          return receipt;
        }} catch (error) {{
          console.error(error);
          toast(errMsg(error), "error");
          return false;
        }} finally {{
          if (button) {{
            button.disabled = false;
            button.textContent = original;
          }}
        }}
      }}

      async function ensureReady() {{
        if (!royaltyContract || !signer) {{
          toast("Hubungkan wallet MetaMask terlebih dahulu.", "error");
          return false;
        }}
        const network = await provider.getNetwork();
        if (network.chainId !== SEPOLIA_CHAIN_ID) {{
          toast("Pindah ke jaringan Sepolia (chain 11155111).", "error");
          btnSwitchSepolia.style.display = "inline-flex";
          return false;
        }}
        return true;
      }}

      async function connectWallet() {{
        try {{
          const eth = getEthereum();
          if (!eth) {{
            toast("MetaMask belum terpasang di browser ini.", "error");
            return;
          }}

          await eth.request({{ method: "eth_requestAccounts" }});
          provider = new ethers.BrowserProvider(eth);
          signer = await provider.getSigner();
          royaltyContract = new ethers.Contract(contractAddress, contractABI, signer);
          walletAddress = await signer.getAddress();

          walletLabel.innerText = shortAddr(walletAddress);
          connectWalletButton.classList.add("is-connected");

          const network = await provider.getNetwork();
          const isSepolia = network.chainId === SEPOLIA_CHAIN_ID;
          $("networkName").innerText = isSepolia ? "Sepolia" : "Chain " + network.chainId.toString();
          btnSwitchSepolia.style.display = isSepolia ? "none" : "inline-flex";

          statusBlockchain.innerText = isSepolia ? "Terhubung (MetaMask)" : "Chain Salah";
          statusBlockchain.className = isSepolia ? "is-on" : "is-off";

          if (!isSepolia) {{
            toast("Jaringan belum sesuai. Klik 'Pindah ke Sepolia' (chain 11155111).", "error");
            return;
          }}

          toast("Wallet terhubung ke Sepolia.", "success");
          await loadTracks();
        }} catch (error) {{
          console.error("Gagal menghubungkan wallet:", error);
          toast("Gagal menghubungkan wallet. " + errMsg(error), "error");
        }}
      }}

      connectWalletButton.addEventListener("click", connectWallet);

      const ethInit = getEthereum();
      if (ethInit) {{
        ethInit.on("accountsChanged", () => connectWallet());
        ethInit.on("chainChanged", () => connectWallet());
      }}

      $("useMyWallet").addEventListener("click", () => {{
        if (!walletAddress) {{
          toast("Hubungkan wallet terlebih dahulu.", "error");
          return;
        }}
        $("alamatPencipta").value = walletAddress;
      }});

      formRegistrasi.addEventListener("submit", async function (event) {{
        event.preventDefault();
        try {{
          if (!(await ensureReady())) return;

          const songId = $("songId").value.trim();
          const judulLagu = $("judulLagu").value.trim();
          const namaPencipta = $("namaPencipta").value.trim();
          const alamatPencipta = $("alamatPencipta").value.trim();

          if (!songId || !judulLagu || !namaPencipta || !alamatPencipta) {{
            toast("Lengkapi semua kolom registrasi.", "error");
            return;
          }}
          if (!ethers.isAddress(alamatPencipta)) {{
            toast("Alamat wallet pencipta tidak valid.", "error");
            return;
          }}

          const receipt = await runTx(
            $("btnRegistrasi"),
            "Mendaftarkan...",
            "Lagu berhasil didaftarkan.",
            () => royaltyContract.registerTrack(songId, judulLagu, namaPencipta, alamatPencipta)
          );
          if (!receipt) return;

          let tokenId = null;
          for (const log of receipt.logs) {{
            if (log.address.toLowerCase() !== contractAddress.toLowerCase()) continue;
            try {{
              const parsed = royaltyContract.interface.parseLog(log);
              if (parsed && parsed.name === "Transfer" && parsed.args.from === ethers.ZeroAddress) {{
                tokenId = parsed.args.tokenId.toString();
                break;
              }}
            }} catch (e) {{}}
          }}

          if (tokenId !== null) {{
            toast("Token ID lagu: #" + tokenId, "success");
          }}

          formRegistrasi.reset();
          await loadTracks(tokenId);
          if (tokenId !== null) {{
            document.getElementById("royalti").scrollIntoView({{ behavior: "smooth" }});
          }}
        }} catch (error) {{
          toast("Registrasi gagal: " + errMsg(error), "error");
        }}
      }});

      async function trackExists(id) {{
        try {{
          await royaltyContract.ownerOf(id);
          return true;
        }} catch (error) {{
          if (error.code === "CALL_EXCEPTION") return false;
          throw error;
        }}
      }}

      async function fetchTrack(id) {{
        const [info, pencipta, artis, label] = await Promise.all([
          royaltyContract.getTrackInfo(id),
          royaltyContract.totalRoyaltyPencipta(id),
          royaltyContract.totalRoyaltyArtis(id),
          royaltyContract.totalRoyaltyLabel(id)
        ]);
        return {{
          id: BigInt(id),
          trackId: info[0],
          songId: info[1],
          judul: info[2],
          royaltyPerPlay: info[3],
          saldo: info[4],
          status: info[5],
          timestamp: info[6],
          distPencipta: pencipta,
          distArtis: artis,
          distLabel: label
        }};
      }}

      async function loadTracks(selectAfter) {{
        if (!royaltyContract) {{
          toast("Hubungkan MetaMask untuk memuat ulang langsung dari wallet, atau refresh halaman untuk data RPC.", "info");
          return;
        }}

        const list = $("trackList");
        list.innerHTML = '<li class="empty">Memuat lagu dari Sepolia...</li>';

        try {{
          const found = [];
          for (let id = 1; id <= MAX_TRACK_SCAN; id++) {{
            if (!(await trackExists(id))) break;
            found.push(id);
          }}

          tracks = await Promise.all(found.map(fetchTrack));
          updateDashboard();
          renderTrackList();

          if (selectAfter !== undefined && selectAfter !== null) {{
            await selectTrack(selectAfter);
          }} else if (selectedId !== null && tracks.some((t) => t.id === selectedId)) {{
            await selectTrack(selectedId);
          }} else if (tracks.length > 0) {{
            await selectTrack(tracks[0].id);
          }} else {{
            selectedId = null;
            renderEmptyDetail();
          }}
        }} catch (error) {{
          console.error("Gagal memuat lagu:", error);
          list.innerHTML = '<li class="empty">Lagu gagal dimuat. Pastikan jaringan MetaMask berada di Sepolia.</li>';
          toast("Gagal memuat lagu: " + errMsg(error), "error");
        }}
      }}

      function updateDashboard() {{
        $("totalLagu").innerText = tracks.length;
        let total = 0n;
        for (const t of tracks) {{
          total += BigInt(t.saldo) + BigInt(t.distPencipta) + BigInt(t.distArtis) + BigInt(t.distLabel);
        }}
        $("totalRoyalti").innerText = fmtEth(total);
      }}

      function renderTrackList() {{
        const list = $("trackList");
        if (tracks.length === 0) {{
          list.innerHTML = '<li class="empty">Belum ada lagu di kontrak Sepolia ini. Daftarkan lagu pertama di bagian Registrasi.</li>';
          return;
        }}

        list.innerHTML = tracks.map((t) => {{
          const st = statusInfo(t.status);
          const current = selectedId !== null && BigInt(t.id) === BigInt(selectedId);
          return `
            <li class="track-item">
              <button type="button" data-id="${{t.id}}" aria-current="${{current}}">
                <span class="t-title">${{esc(t.judul)}}</span>
                <span class="t-meta">
                  <span class="mono">${{esc(t.songId)}}</span>
                  <span class="chip ${{st.cls}}">${{esc(st.label)}}</span>
                </span>
                <span class="t-meta"><span>Saldo</span><span>${{fmtEth(t.saldo)}}</span></span>
              </button>
            </li>`;
        }}).join("");

        list.querySelectorAll("button[data-id]").forEach((btn) => {{
          btn.addEventListener("click", () => selectTrack(BigInt(btn.dataset.id)));
        }});
      }}

      $("btnRefresh").addEventListener("click", () => loadTracks());

      function renderEmptyDetail() {{
        $("trackDetail").innerHTML = '<div class="empty">Pilih satu lagu dari daftar untuk mengelola royaltinya.</div>';
        $("historyList").innerHTML = '<li class="empty">Pilih lagu untuk melihat riwayat transaksinya.</li>';
        $("historySubtitle").innerText = "Semua aktivitas tercatat permanen di blockchain.";
        renderRecord(null, null);
      }}

      async function selectTrack(id) {{
        selectedId = BigInt(id);
        renderTrackList();

        // Jika MetaMask belum terhubung, tampilkan data hasil pembacaan Web3.py dari server
        if (!royaltyContract) {{
          const cached = tracks.find((x) => BigInt(x.id) === selectedId);
          if (cached && cached.people) {{
            const dist = [BigInt(cached.distPencipta), BigInt(cached.distArtis), BigInt(cached.distLabel)];
            renderDetail(cached, cached.people, dist);
            renderHistory(cached, cached.history || []);
            renderRecord(cached, dist);
          }}
          return;
        }}

        const detail = $("trackDetail");
        detail.innerHTML = '<div class="empty">Memuat detail lagu...</div>';

        try {{
          const t = await fetchTrack(selectedId);
          const idx = tracks.findIndex((x) => BigInt(x.id) === selectedId);
          if (idx >= 0) tracks[idx] = t;

          const [creator, artist, label, platform, dist, history] = await Promise.all([
            royaltyContract.getCreatorInfo(selectedId),
            royaltyContract.getArtistInfo(selectedId),
            royaltyContract.getLabelInfo(selectedId),
            royaltyContract.getPlatformInfo(selectedId),
            royaltyContract.getDistributedRoyalty(selectedId),
            royaltyContract.getHistory(selectedId)
          ]);

          if (selectedId !== BigInt(t.id)) return;

          renderDetail(t, {{ creator, artist, label, platform }}, dist);
          renderHistory(t, history);
          renderRecord(t, dist);
          updateDashboard();
          renderTrackList();
        }} catch (error) {{
          console.error("Gagal memuat detail:", error);
          detail.innerHTML = '<div class="empty">Detail lagu gagal dimuat.</div>';
          toast("Gagal memuat detail: " + errMsg(error), "error");
        }}
      }}

      function personRow(roleName, swatch, info) {{
        const name = info[0];
        const addr = info[1];
        const isSet = addr && addr !== ZERO_ADDRESS;
        const isYou = isSet && walletAddress && addr.toLowerCase() === walletAddress.toLowerCase();

        return `
          <li>
            <span class="role"><i class="sw ${{swatch}}"></i>${{roleName}}</span>
            <span class="who">
              ${{isSet
                ? `<b>${{esc(name)}}</b><span class="addr">${{esc(addr)}}</span>`
                : '<span class="unset">Belum ditetapkan</span>'}}
            </span>
            ${{isYou ? '<span class="you">Anda</span>' : "<span></span>"}}
          </li>`;
      }}

      function renderDetail(t, people, dist) {{
        const st = statusInfo(t.status);
        $("trackDetail").innerHTML = `
          <div class="detail-head">
            <div>
              <h3>${{esc(t.judul)}}</h3>
              <p class="sub">${{esc(t.songId)}} · Token #${{t.id}} · Terdaftar ${{fmtDate(t.timestamp)}}</p>
              <p style="margin-top:10px"><span class="chip ${{st.cls}}">${{esc(st.label)}}</span></p>
            </div>
            <div class="balance">
              <small>Saldo royalti</small>
              <strong>${{fmtEth(t.saldo)}}</strong>
            </div>
          </div>

          <div class="detail-section">
            <h4>Pihak terkait</h4>
            <ul class="people">
              ${{personRow("Pencipta", "sw-pencipta", people.creator)}}
              ${{personRow("Artis", "sw-artis", people.artist)}}
              ${{personRow("Label", "sw-label", people.label)}}
              ${{personRow("Platform", "", people.platform)}}
            </ul>
          </div>

          <div class="detail-section">
            <h4>Tetapkan atau ubah pihak</h4>
            <form id="formParty" class="row-form" novalidate>
              <div>
                <label for="partyRole">Peran</label>
                <select id="partyRole">
                  <option value="artist">Artis</option>
                  <option value="label">Label</option>
                  <option value="platform">Platform</option>
                </select>
              </div>
              <div>
                <label for="partyName">Nama</label>
                <input id="partyName" type="text" placeholder="Nama pihak" autocomplete="off">
              </div>
              <div>
                <label for="partyAddr">Alamat wallet</label>
                <input id="partyAddr" class="mono" type="text" placeholder="0x..." autocomplete="off" spellcheck="false">
              </div>
              <button type="submit" class="btn btn-ghost" id="btnParty">Simpan pihak</button>
            </form>
          </div>

          <div class="detail-section">
            <h4>Alur royalti</h4>
            <div class="actions">
              <div class="action-card">
                <b>Aktifkan streaming</b>
                <p>Membuka lagu agar dapat menerima royalti.</p>
                <button type="button" class="btn btn-ghost btn-sm" id="btnActivate">Aktifkan</button>
              </div>
              <div class="action-card">
                <b>Masukkan royalti</b>
                <p>Setor ETH ke saldo royalti lagu ini (khusus wallet Platform).</p>
                <form class="inline" id="formRoyalty" novalidate>
                  <input id="royaltyAmount" type="text" inputmode="decimal" placeholder="0.001" aria-label="Jumlah ETH">
                  <button type="submit" class="btn btn-ghost btn-sm" id="btnRoyalty">Setor</button>
                </form>
              </div>
              <div class="action-card">
                <b>Distribusikan dana</b>
                <p>Bagi saldo ke pencipta, artis, dan label (khusus wallet Label).</p>
                <button type="button" class="btn btn-primary btn-sm" id="btnDistribute">Distribusikan</button>
              </div>
            </div>
          </div>

          <div class="detail-section">
            <h4>Royalti yang sudah dibagikan</h4>
            <div class="distributed">
              <div class="d-pencipta"><small>Pencipta (50%)</small><strong>${{fmtEth(dist[0])}}</strong></div>
              <div class="d-artis"><small>Artis (30%)</small><strong>${{fmtEth(dist[1])}}</strong></div>
              <div class="d-label"><small>Label (20%)</small><strong>${{fmtEth(dist[2])}}</strong></div>
            </div>
          </div>
        `;
        bindDetailActions(t);
      }}

      function bindDetailActions(t) {{
        $("formParty").addEventListener("submit", async (event) => {{
          event.preventDefault();
          if (!(await ensureReady())) return;
          const role = $("partyRole").value;
          const name = $("partyName").value.trim();
          const addr = $("partyAddr").value.trim();
          if (!name || !addr) {{ toast("Isi nama dan alamat wallet.", "error"); return; }}
          if (!ethers.isAddress(addr)) {{ toast("Alamat wallet tidak valid.", "error"); return; }}
          const call = {{
            artist: () => royaltyContract.setArtist(t.id, name, addr),
            label: () => royaltyContract.setLabel(t.id, name, addr),
            platform: () => royaltyContract.setPlatform(t.id, name, addr)
          }}[role];
          const receipt = await runTx($("btnParty"), "Menyimpan...", "Pihak berhasil disimpan.", call);
          if (receipt) await selectTrack(t.id);
        }});

        $("btnActivate").addEventListener("click", async () => {{
          if (!(await ensureReady())) return;
          const receipt = await runTx(
            $("btnActivate"), "Mengaktifkan...", "Streaming diaktifkan.",
            () => royaltyContract.activateStreaming(t.id)
          );
          if (receipt) await selectTrack(t.id);
        }});

        $("formRoyalty").addEventListener("submit", async (event) => {{
          event.preventDefault();
          if (!(await ensureReady())) return;
          let value;
          try {{
            value = ethers.parseEther($("royaltyAmount").value.trim());
          }} catch (e) {{
            toast("Jumlah ETH tidak valid.", "error");
            return;
          }}
          if (value <= 0n) {{ toast("Jumlah harus lebih dari 0.", "error"); return; }}
          const receipt = await runTx(
            $("btnRoyalty"), "Menyetor...", "Royalti berhasil disetor.",
            () => royaltyContract.addRoyalty(t.id, {{ value }})
          );
          if (receipt) await selectTrack(t.id);
        }});

        $("btnDistribute").addEventListener("click", async () => {{
          if (!(await ensureReady())) return;
          const receipt = await runTx(
            $("btnDistribute"), "Mendistribusikan...", "Dana berhasil didistribusikan.",
            () => royaltyContract.distributeFunds(t.id)
          );
          if (receipt) await selectTrack(t.id);
        }});
      }}

      function renderHistory(t, history) {{
        $("historySubtitle").innerText = 'Aktivitas untuk "' + t.judul + '" tercatat permanen di blockchain.';
        const items = Array.from(history).reverse();
        if (items.length === 0) {{
          $("historyList").innerHTML = '<li class="empty">Belum ada aktivitas untuk lagu ini.</li>';
          return;
        }}
        $("historyList").innerHTML = items.map((h) => `
          <li>
            <time>${{fmtDate(h.timestamp)}}</time>
            <div class="what">
              <b>${{esc(h.aktivitas)}}</b>
              <span class="addr">Oleh ${{esc(h.pelaku)}}</span>
            </div>
          </li>
        `).join("");
      }}

      const RING_RADIUS = 134;
      const RING_LENGTH = 2 * Math.PI * RING_RADIUS;

      function setSegment(el, start, length) {{
        el.setAttribute("stroke-dasharray", length.toFixed(2) + " " + (RING_LENGTH - length).toFixed(2));
        el.setAttribute("stroke-dashoffset", (-start).toFixed(2));
      }}

      function renderRecord(t, dist) {{
        const svg = $("recordSvg");
        if (!t) {{
          $("recordTrack").innerText = "Belum ada lagu dipilih";
          $("recordStatus").innerText = "Pilih lagu di Manajemen Royalti";
          svg.classList.remove("is-spinning");
          ["segPencipta", "segArtis", "segLabel"].forEach((id) => setSegment($(id), 0, 0));
          ["legPencipta", "legArtis", "legLabel"].forEach((id) => ($(id).innerText = "-"));
          return;
        }}

        const st = statusInfo(t.status);
        $("recordTrack").innerText = t.judul;
        $("recordStatus").innerText = st.label;
        svg.classList.toggle("is-spinning", st.index === 1);

        const parts = [BigInt(dist[0]), BigInt(dist[1]), BigInt(dist[2])];
        const sum = parts[0] + parts[1] + parts[2];

        if (sum === 0n) {{
          ["segPencipta", "segArtis", "segLabel"].forEach((id) => setSegment($(id), 0, 0));
          ["legPencipta", "legArtis", "legLabel"].forEach((id) => ($(id).innerText = "-"));
          $("recordStatus").innerText = st.label + " · belum ada distribusi";
          return;
        }}

        const pct = parts.map((p) => Number((p * 10000n) / sum) / 10000);
        const gap = 6;
        let start = 0;
        ["segPencipta", "segArtis", "segLabel"].forEach((id, i) => {{
          const length = Math.max(pct[i] * RING_LENGTH - gap, 0);
          setSegment($(id), start, length);
          start += pct[i] * RING_LENGTH;
        }});

        $("legPencipta").innerText = (pct[0] * 100).toFixed(0) + "%";
        $("legArtis").innerText = (pct[1] * 100).toFixed(0) + "%";
        $("legLabel").innerText = (pct[2] * 100).toFixed(0) + "%";
      }}

      // Smooth scroll untuk semua link anchor (#dashboard, #registrasi, #royalti, #riwayat) di dalam iframe
      document.querySelectorAll('a[href^="#"]').forEach((link) => {{
        link.addEventListener("click", (e) => {{
          const targetId = link.getAttribute("href");
          if (!targetId || targetId === "#") return;
          const target = document.querySelector(targetId);
          if (target) {{
            e.preventDefault();
            target.scrollIntoView({{ behavior: "smooth", block: "start" }});
          }}
        }});
      }});

      // Inisialisasi awal dari data Web3.py (server-side Sepolia read)
      (function bootstrapFromWeb3() {{
        tracks = INITIAL_TRACKS.map((t) => ({{
          ...t,
          id: BigInt(t.id),
          trackId: BigInt(t.trackId),
          royaltyPerPlay: BigInt(t.royaltyPerPlay),
          saldo: BigInt(t.saldo),
          distPencipta: BigInt(t.distPencipta),
          distArtis: BigInt(t.distArtis),
          distLabel: BigInt(t.distLabel)
        }}));
        updateDashboard();
        renderTrackList();
        if (tracks.length > 0) {{
          selectTrack(tracks[0].id);
        }} else {{
          renderEmptyDetail();
        }}
      }})();
    </script>
</body>
</html>
"""

components.html(html_app, height=820, scrolling=True)

# =========================
# 5. INSPEKTOR RECEIPT & EVENT (WEB3.PY SERVER-SIDE)
# =========================
with st.expander("🧾 Pemeriksa Receipt & Event Transfer NFT (Web3.py · Sepolia)"):
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Cek Transaction Receipt")
        tx_hash_input = st.text_input("Transaction Hash (0x...)", key="tx_receipt_in")
        if st.button("Periksa Receipt", key="btn_check_receipt"):
            if not tx_hash_input.strip():
                st.warning("Masukkan transaction hash terlebih dahulu.")
            else:
                try:
                    receipt = w3.eth.get_transaction_receipt(tx_hash_input.strip())
                    st.success(
                        f"Status: {'Success' if receipt['status'] == 1 else 'Failed'} | "
                        f"Block #{receipt['blockNumber']} | Gas: {receipt['gasUsed']}"
                    )
                    st.json(
                        {
                            "transactionHash": receipt["transactionHash"].hex(),
                            "from": receipt["from"],
                            "to": receipt["to"],
                            "blockNumber": receipt["blockNumber"],
                            "gasUsed": receipt["gasUsed"],
                            "status": receipt["status"],
                        }
                    )
                except Exception as exc:
                    safe_err = str(exc).replace(rpc_url, "[RPC_URL]")
                    st.error(f"Gagal mengambil receipt: {safe_err}")

    with col2:
        st.subheader("Event Transfer NFT (ERC-721)")
        lookback = st.number_input(
            "Rentang blok ke belakang", min_value=10, max_value=50000, value=5000, step=500
        )
        if st.button("Muat Event Transfer", key="btn_load_events"):
            try:
                curr = w3.eth.block_number
                from_block = max(0, curr - int(lookback))
                logs = []
                used_fallback = False

                try:
                    logs = contract.events.Transfer.get_logs(
                        from_block=from_block, to_block=curr
                    )
                except Exception:
                    # Fallback ke PublicNode jika RPC utama membatasi rentang eth_getLogs (mis. Alchemy Free 10 blok)
                    try:
                        pn_w3 = Web3(
                            Web3.HTTPProvider("https://ethereum-sepolia-rpc.publicnode.com")
                        )
                        pn_contract = pn_w3.eth.contract(address=contract_address, abi=abi)
                        logs = pn_contract.events.Transfer.get_logs(
                            from_block=from_block, to_block=curr
                        )
                        used_fallback = True
                    except Exception:
                        logs = []

                # Jika rentang terbaru kosong atau terpotong pruning, baca event Transfer 1-blok
                # tepat pada blok pencetakan tiap track yang sudah terdaftar.
                if not logs and initial_tracks:
                    mint_logs = []
                    for trk in initial_tracks:
                        hist = trk.get("history") or []
                        if not hist:
                            continue
                        target_ts = int(hist[0]["timestamp"])
                        lo, hi = 0, curr
                        # Estimasi jendela pencarian sekitar 30.000 blok terakhir agar cepat
                        if curr > 30000:
                            lo = curr - 30000
                        while lo < hi:
                            mid = (lo + hi) // 2
                            if w3.eth.get_block(mid)["timestamp"] < target_ts:
                                lo = mid + 1
                            else:
                                hi = mid
                        b_lo = max(0, lo - 1)
                        b_hi = min(curr, lo + 1)
                        mint_logs.extend(
                            contract.events.Transfer.get_logs(
                                from_block=b_lo, to_block=b_hi
                            )
                        )
                    logs = mint_logs

                if logs:
                    if used_fallback:
                        st.caption("Event dimuat melalui fallback RPC Sepolia (PublicNode).")
                    st.dataframe(
                        [
                            {
                                "Block": ev["blockNumber"],
                                "Token ID": ev["args"]["tokenId"],
                                "From": ev["args"]["from"],
                                "To": ev["args"]["to"],
                                "Tx Hash": "0x" + ev["transactionHash"].hex().lstrip("0x"),
                            }
                            for ev in logs
                        ],
                        use_container_width=True,
                        hide_index=True,
                    )
                else:
                    st.info(f"Belum ada event Transfer antara blok {from_block} hingga {curr}.")
            except Exception as exc:
                safe_err = str(exc).replace(rpc_url, "[RPC_URL]")
                st.error(f"Gagal membaca event: {safe_err}")
