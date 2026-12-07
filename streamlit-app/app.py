import json
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
from web3 import Web3

SEPOLIA_CHAIN_ID = 11155111
STATUS_LABELS = {
    0: "REGISTERED",
    1: "STREAMING_ACTIVE",
    2: "ROYALTY_COLLECTED",
    3: "DISTRIBUTED",
}

st.set_page_config(
    page_title="Royalty Hak Cipta — Sepolia DApp",
    page_icon="🎵",
    layout="wide",
)

st.title("🎵 Royalty Hak Cipta — Sepolia DApp")
st.caption("Smart Contract ERC-721 & Distribusi Royalti (Web3.py Read + MetaMask Signer)")


@st.cache_resource
def load_contract_abi():
    abi_path = Path(__file__).parent / "contracts" / "RoyaltyHakCipta.json"
    with open(abi_path, "r", encoding="utf-8") as f:
        artifact = json.load(f)
    return artifact["abi"]


def init_web3():
    if "SEPOLIA_RPC_URL" not in st.secrets or "CONTRACT_ADDRESS" not in st.secrets:
        st.error(
            "Secrets belum dikonfigurasi. Tambahkan `SEPOLIA_RPC_URL` dan `CONTRACT_ADDRESS` "
            "di `.streamlit/secrets.toml` (lokal) atau di Settings > Secrets (Streamlit Cloud)."
        )
        st.stop()

    w3 = Web3(Web3.HTTPProvider(st.secrets["SEPOLIA_RPC_URL"]))
    if not w3.is_connected():
        st.error("RPC tidak terhubung. Periksa `SEPOLIA_RPC_URL` dan kuota provider.")
        st.stop()

    if w3.eth.chain_id != SEPOLIA_CHAIN_ID:
        st.error(f"RPC bukan Sepolia (chain ID terdeteksi: {w3.eth.chain_id}, harus {SEPOLIA_CHAIN_ID}).")
        st.stop()

    abi = load_contract_abi()
    contract_address = Web3.to_checksum_address(st.secrets["CONTRACT_ADDRESS"])
    contract = w3.eth.contract(address=contract_address, abi=abi)
    return w3, contract, contract_address, abi


w3, contract, contract_address, abi = init_web3()

with st.sidebar:
    st.subheader("Status Koneksi Sepolia")
    st.success(f"Terhubung ke Sepolia (Chain ID: {w3.eth.chain_id})")
    st.code(contract_address, language="text")
    st.markdown(
        f"[Lihat Kontrak di Sepolia Etherscan](https://sepolia.etherscan.io/address/{contract_address})"
    )

tab_read, tab_write = st.tabs(["📖 Baca Data Kontrak (Web3.py)", "✍️ Transaksi MetaMask (ethers.js)"])

with tab_read:
    st.subheader("Cek Informasi Lagu & Royalti")
    track_id = st.number_input("Masukkan Track ID", min_value=1, step=1, value=1)

    if st.button("Ambil Data Track", type="primary"):
        try:
            t_id, song_id, judul, royalty_per_play, saldo_wei, status_idx, ts = (
                contract.functions.getTrackInfo(int(track_id)).call()
            )
            owner = contract.functions.getOwner(int(track_id)).call()
            nama_pencipta, addr_pencipta = contract.functions.getCreatorInfo(int(track_id)).call()
            nama_artis, addr_artis = contract.functions.getArtistInfo(int(track_id)).call()
            nama_label, addr_label = contract.functions.getLabelInfo(int(track_id)).call()
            nama_platform, addr_platform = contract.functions.getPlatformInfo(int(track_id)).call()
            dist_pencipta, dist_artis, dist_label = (
                contract.functions.getDistributedRoyalty(int(track_id)).call()
            )
            histories = contract.functions.getHistory(int(track_id)).call()

            col1, col2, col3 = st.columns(3)
            col1.metric("Judul Lagu", judul)
            col2.metric("Status", STATUS_LABELS.get(status_idx, str(status_idx)))
            col3.metric("Saldo Royalti", f"{Web3.from_wei(saldo_wei, 'ether')} ETH")

            st.write(f"**Song ID:** `{song_id}` | **Track ID:** `{t_id}` | **Owner NFT:** `{owner}`")
            st.write(
                f"**Waktu Daftar:** {datetime.fromtimestamp(ts, tz=timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}"
            )

            st.markdown("#### Pihak Terlibat")
            p_col1, p_col2 = st.columns(2)
            p_col1.info(
                f"**Pencipta:** {nama_pencipta or '-'} (`{addr_pencipta}`)\n\n"
                f"**Artis:** {nama_artis or '-'} (`{addr_artis}`)"
            )
            p_col2.info(
                f"**Label:** {nama_label or '-'} (`{addr_label}`)\n\n"
                f"**Platform:** {nama_platform or '-'} (`{addr_platform}`)"
            )

            st.markdown("#### Total Royalti Terdistribusi")
            d1, d2, d3 = st.columns(3)
            d1.metric("Pencipta (50%)", f"{Web3.from_wei(dist_pencipta, 'ether')} ETH")
            d2.metric("Artis (30%)", f"{Web3.from_wei(dist_artis, 'ether')} ETH")
            d3.metric("Label (20%)", f"{Web3.from_wei(dist_label, 'ether')} ETH")

            st.markdown("#### Riwayat Aktivitas")
            if histories:
                rows = [
                    {
                        "Aktivitas": h[0],
                        "Waktu (UTC)": datetime.fromtimestamp(h[1], tz=timezone.utc).strftime(
                            "%Y-%m-%d %H:%M:%S"
                        ),
                        "Pelaku": h[2],
                    }
                    for h in histories
                ]
                st.dataframe(rows, use_container_width=True)
            else:
                st.caption("Belum ada riwayat.")
        except Exception as exc:
            st.error(f"Gagal membaca data track: {exc}")

with tab_write:
    st.subheader("Hubungkan MetaMask & Kirim Transaksi ke Sepolia")
    st.info(
        "Semua transaksi tulis ditandatangani langsung di browser menggunakan MetaMask. "
        "Pastikan jaringan MetaMask berada di **Sepolia (Chain ID 11155111)**."
    )

    abi_json = json.dumps(abi)
    metamask_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8" />
      <script src="https://cdn.jsdelivr.net/npm/ethers@6.13.4/dist/ethers.umd.min.js"></script>
      <style>
        body {{ font-family: sans-serif; color: #e6edf3; background: #0e1117; margin: 0; padding: 8px; }}
        .card {{ border: 1px solid #30363d; border-radius: 8px; padding: 14px; margin-bottom: 12px; background: #161b22; }}
        .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 12px; }}
        label {{ display: block; font-size: 12px; margin-top: 8px; color: #8b949e; }}
        input {{ width: 100%; box-sizing: border-box; padding: 7px; margin-top: 4px; border-radius: 6px; border: 1px solid #30363d; background: #0d1117; color: #e6edf3; }}
        button {{ margin-top: 10px; padding: 8px 14px; border: none; border-radius: 6px; background: #238636; color: white; cursor: pointer; font-weight: 600; }}
        button:hover {{ background: #2ea043; }}
        .btn-warn {{ background: #9e6a03; }}
        .status {{ padding: 10px; border-radius: 6px; background: #0d1117; border: 1px solid #30363d; font-size: 13px; white-space: pre-wrap; word-break: break-all; }}
        a {{ color: #58a6ff; }}
      </style>
    </head>
    <body>
      <div class="card">
        <button onclick="connectWallet()">🔗 Connect MetaMask</button>
        <button class="btn-warn" onclick="switchToSepolia()">🌐 Pindah ke Sepolia</button>
        <p id="walletInfo">Belum terhubung ke MetaMask.</p>
      </div>

      <div class="card">
        <strong>Log Transaksi:</strong>
        <div id="txLog" class="status">Siap mengirim transaksi...</div>
      </div>

      <div class="grid">
        <div class="card">
          <h4>1. Register Track</h4>
          <label>Song ID</label><input id="regSongId" placeholder="SONG-001" />
          <label>Judul Lagu</label><input id="regJudul" placeholder="Lagu Nusantara" />
          <label>Nama Pencipta</label><input id="regNamaPencipta" placeholder="Budi" />
          <label>Alamat Pencipta (0x...)</label><input id="regAddrPencipta" placeholder="0x..." />
          <button onclick="registerTrack()">Daftar Lagu</button>
        </div>

        <div class="card">
          <h4>2. Set Artis</h4>
          <label>Track ID</label><input id="artTrackId" type="number" value="1" />
          <label>Nama Artis</label><input id="artNama" placeholder="Ani" />
          <label>Alamat Artis (0x...)</label><input id="artAddr" placeholder="0x..." />
          <button onclick="setArtist()">Simpan Artis</button>
        </div>

        <div class="card">
          <h4>3. Set Label</h4>
          <label>Track ID</label><input id="lblTrackId" type="number" value="1" />
          <label>Nama Label</label><input id="lblNama" placeholder="Label Musik" />
          <label>Alamat Label (0x...)</label><input id="lblAddr" placeholder="0x..." />
          <button onclick="setLabel()">Simpan Label</button>
        </div>

        <div class="card">
          <h4>4. Set Platform</h4>
          <label>Track ID</label><input id="pltTrackId" type="number" value="1" />
          <label>Nama Platform</label><input id="pltNama" placeholder="StreamID" />
          <label>Alamat Platform (0x...)</label><input id="pltAddr" placeholder="0x..." />
          <button onclick="setPlatform()">Simpan Platform</button>
        </div>

        <div class="card">
          <h4>5. Aktifkan Streaming & Tambah Royalti</h4>
          <label>Track ID (Aktivasi)</label><input id="actTrackId" type="number" value="1" />
          <button onclick="activateStreaming()">Aktifkan Streaming</button>
          <hr style="border-color:#30363d;margin:12px 0;" />
          <label>Track ID (Tambah Royalti)</label><input id="royTrackId" type="number" value="1" />
          <label>Jumlah ETH (contoh: 0.01)</label><input id="royEth" placeholder="0.01" />
          <button onclick="addRoyalty()">Tambah Royalti (ETH)</button>
        </div>

        <div class="card">
          <h4>6. Distribusi Royalti (50:30:20)</h4>
          <label>Track ID</label><input id="distTrackId" type="number" value="1" />
          <button onclick="distributeFunds()">Distribusikan Royalti</button>
        </div>
      </div>

      <script>
        const CONTRACT_ADDRESS = {json.dumps(contract_address)};
        const CONTRACT_ABI = {abi_json};
        const SEPOLIA_CHAIN_HEX = "0xaa36a7";

        function log(msg) {{
          document.getElementById("txLog").innerHTML = msg;
        }}

        function getEthereumProvider() {{
          if (window.ethereum) return window.ethereum;
          try {{
            if (window.parent && window.parent.ethereum) return window.parent.ethereum;
          }} catch (e) {{}}
          try {{
            if (window.top && window.top.ethereum) return window.top.ethereum;
          }} catch (e) {{}}
          return null;
        }}

        async function getSignerContract() {{
          const eth = getEthereumProvider();
          if (!eth) {{
            throw new Error("MetaMask tidak ditemukan. Pastikan extension MetaMask aktif di browser.");
          }}
          const provider = new ethers.BrowserProvider(eth);
          const network = await provider.getNetwork();
          if (Number(network.chainId) !== 11155111) {{
            throw new Error("Jaringan MetaMask bukan Sepolia (11155111). Klik 'Pindah ke Sepolia'.");
          }}
          const signer = await provider.getSigner();
          return new ethers.Contract(CONTRACT_ADDRESS, CONTRACT_ABI, signer);
        }}

        async function connectWallet() {{
          try {{
            const eth = getEthereumProvider();
            if (!eth) throw new Error("MetaMask tidak ditemukan (window.ethereum / parent.ethereum kosong).");
            const accounts = await eth.request({{ method: "eth_requestAccounts" }});
            const chainHex = await eth.request({{ method: "eth_chainId" }});
            const chainId = parseInt(chainHex, 16);
            document.getElementById("walletInfo").innerText =
              `Akun: ${{accounts[0]}} | Chain ID: ${{chainId}} ${{chainId === 11155111 ? "(Sepolia OK)" : "(BUKAN Sepolia!)"}}`;
            log("✅ MetaMask terhubung: " + accounts[0]);
          }} catch (e) {{
            log("❌ Error MetaMask: " + (e.message || e));
          }}
        }}

        async function switchToSepolia() {{
          try {{
            const eth = getEthereumProvider();
            if (!eth) throw new Error("MetaMask tidak ditemukan.");
            try {{
              await eth.request({{
                method: "wallet_switchEthereumChain",
                params: [{{ chainId: SEPOLIA_CHAIN_HEX }}]
              }});
            }} catch (switchError) {{
              if (switchError.code === 4902) {{
                await eth.request({{
                  method: "wallet_addEthereumChain",
                  params: [{{
                    chainId: SEPOLIA_CHAIN_HEX,
                    chainName: "Sepolia test network",
                    nativeCurrency: {{ name: "SepoliaETH", symbol: "ETH", decimals: 18 }},
                    rpcUrls: ["https://ethereum-sepolia-rpc.publicnode.com"],
                    blockExplorerUrls: ["https://sepolia.etherscan.io"]
                  }}]
                }});
              }} else {{
                throw switchError;
              }}
            }}
            await connectWallet();
          }} catch (e) {{
            log("❌ Gagal pindah jaringan: " + (e.message || e));
          }}
        }}

        async function sendTx(fnPromise) {{
          try {{
            log("Menunggu konfirmasi di MetaMask...");
            const tx = await fnPromise;
            log(`Transaksi dikirim! Hash: <a href="https://sepolia.etherscan.io/tx/${{tx.hash}}" target="_blank">${{tx.hash}}</a>\\nMenunggu konfirmasi blok...`);
            const receipt = await tx.wait();
            log(`✅ Sukses di blok #${{receipt.blockNumber}}!\\nHash: <a href="https://sepolia.etherscan.io/tx/${{tx.hash}}" target="_blank">${{tx.hash}}</a>`);
          }} catch (e) {{
            log("❌ Transaksi gagal: " + (e.shortMessage || e.reason || e.message || e));
          }}
        }}

        async function registerTrack() {{
          const c = await getSignerContract();
          await sendTx(c.registerTrack(
            document.getElementById("regSongId").value,
            document.getElementById("regJudul").value,
            document.getElementById("regNamaPencipta").value,
            document.getElementById("regAddrPencipta").value
          ));
        }}

        async function setArtist() {{
          const c = await getSignerContract();
          await sendTx(c.setArtist(
            BigInt(document.getElementById("artTrackId").value),
            document.getElementById("artNama").value,
            document.getElementById("artAddr").value
          ));
        }}

        async function setLabel() {{
          const c = await getSignerContract();
          await sendTx(c.setLabel(
            BigInt(document.getElementById("lblTrackId").value),
            document.getElementById("lblNama").value,
            document.getElementById("lblAddr").value
          ));
        }}

        async function setPlatform() {{
          const c = await getSignerContract();
          await sendTx(c.setPlatform(
            BigInt(document.getElementById("pltTrackId").value),
            document.getElementById("pltNama").value,
            document.getElementById("pltAddr").value
          ));
        }}

        async function activateStreaming() {{
          const c = await getSignerContract();
          await sendTx(c.activateStreaming(BigInt(document.getElementById("actTrackId").value)));
        }}

        async function addRoyalty() {{
          const c = await getSignerContract();
          const wei = ethers.parseEther(document.getElementById("royEth").value || "0");
          await sendTx(c.addRoyalty(BigInt(document.getElementById("royTrackId").value), {{ value: wei }}));
        }}

        async function distributeFunds() {{
          const c = await getSignerContract();
          await sendTx(c.distributeFunds(BigInt(document.getElementById("distTrackId").value)));
        }}
      </script>
    </body>
    </html>
    """
    components.html(metamask_html, height=820, scrolling=True)
