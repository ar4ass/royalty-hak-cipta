const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("Audit Keamanan RoyaltyHakCipta (CEI & ReentrancyGuard)", function () {
    let royalty;
    let attacker;
    let owner;
    let pencipta;
    let artis;
    let label;
    let platform;
    let orangLain;

    beforeEach(async function () {
        [owner, pencipta, artis, label, platform, orangLain] =
            await ethers.getSigners();

        const RoyaltyHakCipta =
            await ethers.getContractFactory("RoyaltyHakCipta");
        royalty = await RoyaltyHakCipta.deploy();
        await royalty.waitForDeployment();

        const AttackerRoyalty =
            await ethers.getContractFactory("AttackerRoyalty");
        attacker = await AttackerRoyalty.deploy(await royalty.getAddress());
        await attacker.waitForDeployment();
    });

    it("Harus memenuhi pola CEI dan menolak reentrancy pada registerTrack", async function () {
        const attackerAddress = await attacker.getAddress();
        await attacker.serangRegisterTrack(
            "MUS-2026-001",
            "Lagu Uji CEI",
            "Ananda",
            attackerAddress
        );

        expect(await attacker.dataSudahTerisiSaatCallback()).to.equal(true);
        expect(await attacker.reentrancyRegisterDitolak()).to.equal(true);
    });

    it("Harus menolak serangan reentrancy pada distributeFunds dan melindungi saldo track lain", async function () {
        const attackerAddress = await attacker.getAddress();
        const royaltyAddress = await royalty.getAddress();

        // Setup Track 1 dengan kontrak penyerang sebagai label
        await royalty.registerTrack("MUS-001", "Lagu 1", "Ananda", pencipta.address);
        await royalty.connect(pencipta).setArtist(1, "Artis 1", artis.address);
        await royalty.connect(pencipta).setLabel(1, "Label Penyerang", attackerAddress);
        await royalty.connect(pencipta).setPlatform(1, "Platform 1", platform.address);
        await royalty.connect(pencipta).activateStreaming(1);

        // Setup Track 2 sebagai saldo cadangan di kontrak untuk membuktikan dana tidak terkuras
        await royalty.registerTrack("MUS-002", "Lagu 2", "Budi", pencipta.address);
        await royalty.connect(pencipta).setArtist(2, "Artis 2", artis.address);
        await royalty.connect(pencipta).setLabel(2, "Label 2", label.address);
        await royalty.connect(pencipta).setPlatform(2, "Platform 1", platform.address);
        await royalty.connect(pencipta).activateStreaming(2);

        const satuEth = ethers.parseEther("1");
        await royalty.connect(platform).addRoyalty(1, { value: satuEth });
        await royalty.connect(platform).addRoyalty(2, { value: satuEth });

        await attacker.serangDistributeFunds(1);

        expect(await attacker.reentrancyDistributeDitolak()).to.equal(true);
        expect(await ethers.provider.getBalance(attackerAddress)).to.equal(
            ethers.parseEther("0.2")
        );
        expect(await ethers.provider.getBalance(royaltyAddress)).to.equal(satuEth);
    });

    it("Harus menolak distribusi royalty jika dipanggil selain label", async function () {
        await royalty.registerTrack("MUS-001", "Lagu 1", "Ananda", pencipta.address);
        await royalty.connect(pencipta).setArtist(1, "Artis 1", artis.address);
        await royalty.connect(pencipta).setLabel(1, "Label Musik", label.address);
        await royalty.connect(pencipta).setPlatform(1, "Platform 1", platform.address);
        await royalty.connect(pencipta).activateStreaming(1);

        await royalty.connect(platform).addRoyalty(1, { value: ethers.parseEther("1") });

        await expect(
            royalty.connect(orangLain).distributeFunds(1)
        ).to.be.revertedWith("Hanya label yang dapat mendistribusikan royalty");
    });

    it("Harus menolak distribusi royalty ganda ketika saldo sudah 0", async function () {
        await royalty.registerTrack("MUS-001", "Lagu 1", "Ananda", pencipta.address);
        await royalty.connect(pencipta).setArtist(1, "Artis 1", artis.address);
        await royalty.connect(pencipta).setLabel(1, "Label Musik", label.address);
        await royalty.connect(pencipta).setPlatform(1, "Platform 1", platform.address);
        await royalty.connect(pencipta).activateStreaming(1);

        await royalty.connect(platform).addRoyalty(1, { value: ethers.parseEther("1") });
        await royalty.connect(label).distributeFunds(1);

        await expect(
            royalty.connect(label).distributeFunds(1)
        ).to.be.revertedWith("Royalty belum terkumpul untuk didistribusikan");
    });

    it("Harus menolak pendaftaran lagu jika input kosong atau alamat pencipta nol", async function () {
        await expect(
            royalty.registerTrack("", "Lagu 1", "Ananda", pencipta.address)
        ).to.be.revertedWith("Song ID tidak boleh kosong");

        await expect(
            royalty.registerTrack("MUS-001", "Lagu 1", "Ananda", ethers.ZeroAddress)
        ).to.be.revertedWith("Alamat pencipta tidak valid");
    });
});
