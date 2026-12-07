import json
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
from web3 import Web3

SEPOLIA_CHAIN_ID = 11155111

st.set_page_config(
    page_title="RoyaltyChain — Sepolia DApp",
    page_icon="🎵",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Hilangkan padding berlebih agar tampilan HTML asli memenuhi layar
st.markdown(
    """
    <style>
      .block-container {
        padding-top: 1rem;
        padding-bottom: 0.5rem;
        padding-left: 1rem;
        padding-right: 1rem;
        max-width: 100%;
      }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def load_contract_abi():
    abi_path = Path(__file__).resolve().parent / "contracts" / "RoyaltyHakCipta.json"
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
        st.error(
            f"RPC bukan Sepolia (chain ID terdeteksi: {w3.eth.chain_id}, harus {SEPOLIA_CHAIN_ID})."
        )
        st.stop()

    abi = load_contract_abi()
    contract_address = Web3.to_checksum_address(st.secrets["CONTRACT_ADDRESS"])
    contract = w3.eth.contract(address=contract_address, abi=abi)
    return w3, contract, contract_address, abi


def build_frontend_html(contract_address: str, abi: list) -> str:
    frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
    html = (frontend_dir / "index.html").read_text(encoding="utf-8")
    css = (frontend_dir / "style.css").read_text(encoding="utf-8")
    app_js = (frontend_dir / "app.js").read_text(encoding="utf-8")

    # Sesuaikan app.js agar berjalan di Sepolia (11155111) dan mendukung iframe Streamlit
    provider_helper = """
function getEthereumProvider() {
    if (window.ethereum) return window.ethereum;
    try {
        if (window.parent && window.parent.ethereum) return window.parent.ethereum;
    } catch (e) {}
    try {
        if (window.top && window.top.ethereum) return window.top.ethereum;
    } catch (e) {}
    return null;
}

async function ensureSepoliaNetwork(eth) {
    try {
        await eth.request({
            method: "wallet_switchEthereumChain",
            params: [{ chainId: "0xaa36a7" }]
        });
    } catch (switchError) {
        if (switchError.code === 4902) {
            await eth.request({
                method: "wallet_addEthereumChain",
                params: [{
                    chainId: "0xaa36a7",
                    chainName: "Sepolia test network",
                    nativeCurrency: { name: "SepoliaETH", symbol: "ETH", decimals: 18 },
                    rpcUrls: ["https://ethereum-sepolia-rpc.publicnode.com"],
                    blockExplorerUrls: ["https://sepolia.etherscan.io"]
                }]
            });
        } else {
            throw switchError;
        }
    }
}
"""
    app_js = provider_helper + "\n" + app_js
    app_js = app_js.replace("const HARDHAT_CHAIN_ID = 31337n;", "const HARDHAT_CHAIN_ID = 11155111n;")
    app_js = app_js.replace('"Hardhat Local"', '"Sepolia Testnet"')
    app_js = app_js.replace(
        "Pindah ke jaringan Hardhat Local (chain 31337).",
        "Pindah ke jaringan Sepolia (chain 11155111).",
    )
    app_js = app_js.replace(
        "Jaringan belum sesuai. Gunakan Hardhat Local (chain 31337).",
        "Jaringan belum sesuai. Gunakan Sepolia (chain 11155111).",
    )
    app_js = app_js.replace(
        """        if (!window.ethereum) {
            toast("MetaMask belum terpasang.", "error");
            return;
        }

        // Meminta pengguna memilih akun
        await window.ethereum.request({
            method: "eth_requestAccounts"
        });

        // Membuat provider Ethers.js
        provider = new ethers.BrowserProvider(window.ethereum);""",
        """        const eth = getEthereumProvider();
        if (!eth) {
            toast("MetaMask belum terpasang atau terblokir iframe.", "error");
            return;
        }

        // Meminta pengguna memilih akun
        await eth.request({
            method: "eth_requestAccounts"
        });

        // Pindah ke Sepolia jika belum di Sepolia
        const currentChain = await eth.request({ method: "eth_chainId" });
        if (parseInt(currentChain, 16) !== 11155111) {
            await ensureSepoliaNetwork(eth);
        }

        // Membuat provider Ethers.js
        provider = new ethers.BrowserProvider(eth);""",
    )
    app_js = app_js.replace(
        """if (window.ethereum) {
    window.ethereum.on("accountsChanged", () => window.location.reload());
    window.ethereum.on("chainChanged", () => window.location.reload());
}""",
        """const _ethEvents = getEthereumProvider();
if (_ethEvents) {
    _ethEvents.on("accountsChanged", () => window.location.reload());
    _ethEvents.on("chainChanged", () => window.location.reload());
}""",
    )

    contract_js = (
        f"const contractAddress = {json.dumps(contract_address)};\n"
        f"const contractABI = {json.dumps(abi)};\n"
    )

    html = html.replace('<link rel="stylesheet" href="style.css">', f"<style>\n{css}\n</style>")
    html = html.replace(
        '<script src="contract.js"></script>', f"<script>\n{contract_js}\n</script>"
    )
    html = html.replace('<script src="app.js"></script>', f"<script>\n{app_js}\n</script>")
    return html


w3, contract, contract_address, abi = init_web3()

try:
    token_name = contract.functions.name().call()
    token_symbol = contract.functions.symbol().call()
    token_label = f"{token_name} ({token_symbol})"
except Exception:
    token_label = "RoyaltyHakCipta"

# Bar status Web3.py ringkas di atas UI utama
col_a, col_b, col_c = st.columns([3, 3, 2])
col_a.success(f"Web3.py Terhubung • Sepolia ({w3.eth.chain_id}) • {token_label}")
col_b.caption(f"Contract: `{contract_address}`")
col_c.markdown(
    f"[Lihat di Sepolia Etherscan](https://sepolia.etherscan.io/address/{contract_address})"
)

with st.expander("🔍 Baca Data Kontrak via Web3.py (Server RPC Sepolia)", expanded=False):
    c_id, c_btn = st.columns([1, 3])
    q_track_id = c_id.number_input("Track ID", min_value=1, step=1, value=1, key="w3_track_id")
    if c_btn.button("Baca via Web3.py", key="w3_read_btn"):
        try:
            t_id, song_id, judul, _, saldo_wei, status_idx, _ = (
                contract.functions.getTrackInfo(int(q_track_id)).call()
            )
            owner = contract.functions.getOwner(int(q_track_id)).call()
            nama_p, addr_p = contract.functions.getCreatorInfo(int(q_track_id)).call()
            dist_p, dist_a, dist_l = contract.functions.getDistributedRoyalty(int(q_track_id)).call()
            histories = contract.functions.getHistory(int(q_track_id)).call()
            status_map = {
                0: "REGISTERED",
                1: "STREAMING_ACTIVE",
                2: "ROYALTY_COLLECTED",
                3: "DISTRIBUTED",
            }
            st.write(
                f"**Track #{t_id}** (`{song_id}`) — **{judul}** | "
                f"Status: `{status_map.get(status_idx, status_idx)}` | "
                f"Saldo: `{Web3.from_wei(saldo_wei, 'ether')} ETH`"
            )
            st.write(f"Owner NFT: `{owner}` | Pencipta: {nama_p} (`{addr_p}`)")
            st.write(
                f"Terdistribusi — Pencipta: `{Web3.from_wei(dist_p, 'ether')} ETH`, "
                f"Artis: `{Web3.from_wei(dist_a, 'ether')} ETH`, "
                f"Label: `{Web3.from_wei(dist_l, 'ether')} ETH` | "
                f"Jumlah Riwayat: `{len(histories)}`"
            )
        except Exception as exc:
            st.warning(f"Track tidak ditemukan atau gagal dibaca: {exc}")

frontend_html = build_frontend_html(contract_address, abi)
components.html(frontend_html, height=1750, scrolling=True)
