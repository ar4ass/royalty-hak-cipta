const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("Audit Keamanan - RoyaltyHakCipta", function () {

    let royalty;
    let owner;
    let pencipta;
    let artis;
    let label;
    let platform;
    let penyerang;

    beforeEach(async function () {

        [
            owner,
            pencipta,
            artis,
            label,
            platform,
            penyerang
        ] = await ethers.getSigners();

        const RoyaltyHakCipta =
            await ethers.getContractFactory("RoyaltyHakCipta");

        royalty = await RoyaltyHakCipta.deploy();

        await royalty.waitForDeployment();

    });

    it("A1/A2/E1/S3: Penyerang tanpa hak dapat mengambil alih label & artis lalu mencuri 50% royalti", async function () {

        // 1. Setup track sah oleh owner dan pihak-pihak resmi
        await royalty.connect(owner).registerTrack(
            "MUS-2026-001",
            "Lagu Korban",
            "Ananda",
            pencipta.address
        );

        await royalty.connect(owner).setArtist(
            1,
            "Artis Asli",
            artis.address
        );

        await royalty.connect(owner).setLabel(
            1,
            "Label Asli",
            label.address
        );

        await royalty.connect(owner).setPlatform(
            1,
            "Platform Asli",
            platform.address
        );

        await royalty.connect(owner).activateStreaming(1);

        // 2. Platform menyetor dana royalti sebesar 10 ETH
        const jumlahRoyalty = ethers.parseEther("10");

        await royalty.connect(platform).addRoyalty(1, {
            value: jumlahRoyalty
        });

        // 3. Penyerang tanpa hak apa pun mengganti alamat artis & label menjadi miliknya
        await royalty.connect(penyerang).setArtist(
            1,
            "Artis Palsu",
            penyerang.address
        );

        await royalty.connect(penyerang).setLabel(
            1,
            "Label Palsu",
            penyerang.address
        );

        const dataArtis = await royalty.getArtistInfo(1);
        const dataLabel = await royalty.getLabelInfo(1);

        expect(dataArtis[1]).to.equal(penyerang.address);
        expect(dataLabel[1]).to.equal(penyerang.address);

        // 4. Catat saldo ETH sebelum distribusi
        const saldoArtisSebelum = await ethers.provider.getBalance(artis.address);
        const saldoLabelSebelum = await ethers.provider.getBalance(label.address);
        const saldoPenyerangSebelum = await ethers.provider.getBalance(penyerang.address);

        // 5. Penyerang (yang kini tercatat sebagai label) mendistribusikan dana royalti
        const tx = await royalty.connect(penyerang).distributeFunds(1);
        const receipt = await tx.wait();
        const gasCost = receipt.gasUsed * receipt.gasPrice;

        // 6. Verifikasi artis & label asli tidak menerima apa pun,
        //    sedangkan penyerang mencuri 50% royalti (30% artis + 20% label = 5 ETH)
        const saldoArtisSesudah = await ethers.provider.getBalance(artis.address);
        const saldoLabelSesudah = await ethers.provider.getBalance(label.address);
        const saldoPenyerangSesudah = await ethers.provider.getBalance(penyerang.address);

        expect(saldoArtisSesudah - saldoArtisSebelum).to.equal(0n);
        expect(saldoLabelSesudah - saldoLabelSebelum).to.equal(0n);
        expect(saldoPenyerangSesudah - saldoPenyerangSebelum + gasCost)
            .to.equal(ethers.parseEther("5"));

        const track = await royalty.getTrackInfo(1);
        expect(track[4]).to.equal(0n);
        expect(track[5]).to.equal(3n);

    });

});
