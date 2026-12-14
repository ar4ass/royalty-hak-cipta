const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("Audit Keamanan (Verifikasi Perbaikan A1/A2/E1/S3, D2, D3, E3, F2)", function () {
    let royalty;
    let owner;
    let pencipta;
    let artis;
    let label;
    let platform;
    let penyerang;

    beforeEach(async function () {
        [owner, pencipta, artis, label, platform, penyerang] =
            await ethers.getSigners();

        const RoyaltyHakCipta =
            await ethers.getContractFactory("RoyaltyHakCipta");
        royalty = await RoyaltyHakCipta.deploy();
        await royalty.waitForDeployment();
    });

    it("A1/A2/E1/S3: Penyerang tanpa hak ditolak mengambil alih artis, label, platform, atau streaming", async function () {
        await royalty.connect(owner).registerTrack(
            "MUS-2026-001",
            "Lagu Terlindungi",
            "Ananda",
            pencipta.address
        );

        await expect(
            royalty.connect(penyerang).setArtist(1, "Artis Palsu", penyerang.address)
        ).to.be.revertedWith("Hanya pemilik track yang berhak");

        await expect(
            royalty.connect(penyerang).setLabel(1, "Label Palsu", penyerang.address)
        ).to.be.revertedWith("Hanya pemilik track yang berhak");

        await expect(
            royalty.connect(penyerang).setPlatform(1, "Platform Palsu", penyerang.address)
        ).to.be.revertedWith("Hanya pemilik track yang berhak");

        await expect(
            royalty.connect(penyerang).activateStreaming(1)
        ).to.be.revertedWith("Hanya pemilik track yang berhak");
    });

    it("D2: Validasi urutan transisi Status dan penguncian peserta setelah streaming aktif", async function () {
        await royalty.registerTrack("MUS-001", "Lagu 1", "Ananda", pencipta.address);

        // Tidak bisa aktifkan streaming sebelum semua pihak diisi
        await expect(
            royalty.connect(pencipta).activateStreaming(1)
        ).to.be.revertedWith("Semua pihak terkait harus diatur terlebih dahulu");

        await royalty.connect(pencipta).setArtist(1, "Artis", artis.address);
        await royalty.connect(pencipta).setLabel(1, "Label", label.address);
        await royalty.connect(pencipta).setPlatform(1, "Platform", platform.address);

        // Tidak bisa setor royalti sebelum streaming aktif
        await expect(
            royalty.connect(platform).addRoyalty(1, { value: ethers.parseEther("1") })
        ).to.be.revertedWith("Streaming belum diaktifkan");

        await royalty.connect(pencipta).activateStreaming(1);

        // Peserta terkunci setelah status != REGISTERED
        await expect(
            royalty.connect(pencipta).setLabel(1, "Label Baru", penyerang.address)
        ).to.be.revertedWith("Pihak hanya dapat diubah saat status REGISTERED");

        await royalty.connect(platform).addRoyalty(1, { value: ethers.parseEther("1") });
        await royalty.connect(label).distributeFunds(1);

        // Tidak bisa memundurkan status setelah DISTRIBUTED
        await expect(
            royalty.connect(pencipta).activateStreaming(1)
        ).to.be.revertedWith("Status track harus REGISTERED");
    });

    it("E3, D3 & F2: Ownable aktif, event kustom terpancar, dan paginasi history bekerja", async function () {
        expect(await royalty.owner()).to.equal(owner.address);

        await expect(
            royalty.registerTrack("MUS-001", "Lagu 1", "Ananda", pencipta.address)
        ).to.emit(royalty, "TrackRegistered").withArgs(1n, "MUS-001", "Lagu 1", pencipta.address);

        expect(await royalty.ownerOf(1)).to.equal(pencipta.address);

        await expect(
            royalty.connect(pencipta).setArtist(1, "Artis", artis.address)
        ).to.emit(royalty, "ParticipantUpdated");

        await royalty.connect(pencipta).setLabel(1, "Label", label.address);
        await royalty.connect(pencipta).setPlatform(1, "Platform", platform.address);
        await royalty.connect(pencipta).activateStreaming(1);

        expect(await royalty.getHistoryCount(1)).to.equal(5n);
        const page1 = await royalty.getHistoryPaginated(1, 0, 2);
        const page2 = await royalty.getHistoryPaginated(1, 2, 10);
        expect(page1.length).to.equal(2);
        expect(page2.length).to.equal(3);
    });
});
