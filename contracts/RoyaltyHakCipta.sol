// SPDX-License-Identifier: MIT

pragma solidity ^0.8.28;

import "@openzeppelin/contracts/token/ERC721/ERC721.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import "@openzeppelin/contracts/access/Ownable.sol";

contract RoyaltyHakCipta is ERC721, ReentrancyGuard, Ownable {

    constructor()
        ERC721("Royalty Hak Cipta", "RHC")
        Ownable(msg.sender)
    {}

    // =========================
    // STATUS
    // =========================

    enum Status {
        REGISTERED,
        STREAMING_ACTIVE,
        ROYALTY_COLLECTED,
        DISTRIBUTED
    }

    // =========================
    // DATA LAGU
    // =========================

    struct Track {
        uint256 trackId;
        string songId;
        string judulLagu;
        uint256 royaltyPerPlay;
        uint256 saldoRoyalty;
        Status status;
        uint256 timestamp;
    }

    mapping(uint256 => Track) public tracks;
    uint256 private nextTokenId = 1;

    // =========================
    // DATA PIHAK TERLIBAT
    // =========================

    struct Participants {
        string namaPencipta;
        address pencipta;
        string namaArtis;
        address artis;
        string namaLabel;
        address label;
        string namaPlatform;
        address platform;
    }

    mapping(uint256 => Participants) public participants;

    mapping(uint256 => uint256) public totalRoyaltyPencipta;
    mapping(uint256 => uint256) public totalRoyaltyArtis;
    mapping(uint256 => uint256) public totalRoyaltyLabel;

    // =========================
    // HISTORY
    // =========================

    struct History {
        string aktivitas;
        uint256 timestamp;
        address pelaku;
    }

    mapping(uint256 => History[]) public histories;

    // =========================
    // EVENTS (D3)
    // =========================

    event TrackRegistered(
        uint256 indexed trackId,
        string songId,
        string judulLagu,
        address indexed pencipta
    );

    event ParticipantUpdated(
        uint256 indexed trackId,
        string peran,
        string nama,
        address indexed alamat
    );

    event StreamingActivated(
        uint256 indexed trackId,
        address indexed pelaku
    );

    event RoyaltyAdded(
        uint256 indexed trackId,
        address indexed platform,
        uint256 amount
    );

    event RoyaltyDistributed(
        uint256 indexed trackId,
        address indexed label,
        uint256 bagianPencipta,
        uint256 bagianArtis,
        uint256 bagianLabel
    );

    // =========================
    // MODIFIERS (A1, A2, E1, S3)
    // =========================

    function _requireTrackExists(uint256 _trackId) internal view {
        require(tracks[_trackId].trackId != 0, "Track tidak ditemukan");
    }

    function _requireTrackOwner(uint256 _trackId) internal view {
        _requireTrackExists(_trackId);
        require(ownerOf(_trackId) == msg.sender, "Hanya pemilik track yang berhak");
    }

    function _requirePlatform(uint256 _trackId) internal view {
        _requireTrackExists(_trackId);
        require(participants[_trackId].platform != address(0), "Platform belum diatur");
        require(msg.sender == participants[_trackId].platform, "Hanya platform yang dapat menambahkan royalty");
    }

    function _requireLabel(uint256 _trackId) internal view {
        _requireTrackExists(_trackId);
        require(participants[_trackId].label != address(0), "Label belum diatur");
        require(msg.sender == participants[_trackId].label, "Hanya label yang dapat mendistribusikan royalty");
    }

    modifier trackExists(uint256 _trackId) {
        _requireTrackExists(_trackId);
        _;
    }

    modifier onlyTrackOwner(uint256 _trackId) {
        _requireTrackOwner(_trackId);
        _;
    }

    modifier onlyPlatform(uint256 _trackId) {
        _requirePlatform(_trackId);
        _;
    }

    modifier onlyLabel(uint256 _trackId) {
        _requireLabel(_trackId);
        _;
    }

    // =========================
    // TOKENISASI NFT (ERC-721)
    // =========================

    function getOwner(uint256 tokenId) public view returns (address) {
        return ownerOf(tokenId);
    }

    // =========================
    // REGISTER LAGU (CEI + nonReentrant + E3 Sync)
    // =========================

    function registerTrack(
        string memory _songId,
        string memory _judulLagu,
        string memory _namaPencipta,
        address _pencipta
    ) external nonReentrant {
        // 1. CHECKS
        require(
            bytes(_songId).length > 0,
            "Song ID tidak boleh kosong"
        );

        require(
            bytes(_judulLagu).length > 0,
            "Judul lagu tidak boleh kosong"
        );

        require(
            bytes(_namaPencipta).length > 0,
            "Nama pencipta tidak boleh kosong"
        );

        require(
            _pencipta != address(0),
            "Alamat pencipta tidak valid"
        );

        // 2. EFFECTS
        uint256 id = nextTokenId;
        nextTokenId++;

        Track storage track = tracks[id];
        track.trackId = id;
        track.songId = _songId;
        track.judulLagu = _judulLagu;
        track.royaltyPerPlay = 1000;
        track.saldoRoyalty = 0;
        track.status = Status.REGISTERED;
        track.timestamp = block.timestamp;

        participants[id].namaPencipta = _namaPencipta;
        participants[id].pencipta = _pencipta;

        histories[id].push(
            History(
                "Lagu didaftarkan",
                block.timestamp,
                msg.sender
            )
        );

        emit TrackRegistered(id, _songId, _judulLagu, _pencipta);

        // 3. INTERACTIONS (E3: NFT dicetak ke pemilik/pencipta)
        _safeMint(_pencipta, id);
    }

    // =========================
    // SET ARTIS (onlyTrackOwner + D2 lock)
    // =========================

    function setArtist(
        uint256 _trackId,
        string memory _namaArtis,
        address _artis
    ) external onlyTrackOwner(_trackId) {
        require(
            tracks[_trackId].status == Status.REGISTERED &&
                tracks[_trackId].saldoRoyalty == 0,
            "Pihak hanya dapat diubah saat status REGISTERED"
        );

        require(
            bytes(_namaArtis).length > 0,
            "Nama artis tidak boleh kosong"
        );

        require(
            _artis != address(0),
            "Alamat artis tidak valid"
        );

        participants[_trackId].namaArtis = _namaArtis;
        participants[_trackId].artis = _artis;
        histories[_trackId].push(
            History(
                "Data artis ditambahkan",
                block.timestamp,
                msg.sender
            )
        );

        emit ParticipantUpdated(_trackId, "Artis", _namaArtis, _artis);
    }

    // =========================
    // SET LABEL (onlyTrackOwner + D2 lock)
    // =========================

    function setLabel(
        uint256 _trackId,
        string memory _namaLabel,
        address _label
    ) external onlyTrackOwner(_trackId) {
        require(
            tracks[_trackId].status == Status.REGISTERED &&
                tracks[_trackId].saldoRoyalty == 0,
            "Pihak hanya dapat diubah saat status REGISTERED"
        );

        require(
            bytes(_namaLabel).length > 0,
            "Nama label tidak boleh kosong"
        );

        require(
            _label != address(0),
            "Alamat label tidak valid"
        );

        participants[_trackId].namaLabel = _namaLabel;
        participants[_trackId].label = _label;
        histories[_trackId].push(
            History(
                "Data label ditambahkan",
                block.timestamp,
                msg.sender
            )
        );

        emit ParticipantUpdated(_trackId, "Label", _namaLabel, _label);
    }

    // =========================
    // SET PLATFORM (onlyTrackOwner + D2 lock)
    // =========================

    function setPlatform(
        uint256 _trackId,
        string memory _namaPlatform,
        address _platform
    ) external onlyTrackOwner(_trackId) {
        require(
            tracks[_trackId].status == Status.REGISTERED &&
                tracks[_trackId].saldoRoyalty == 0,
            "Pihak hanya dapat diubah saat status REGISTERED"
        );

        require(
            bytes(_namaPlatform).length > 0,
            "Nama platform tidak boleh kosong"
        );

        require(
            _platform != address(0),
            "Alamat platform tidak valid"
        );

        participants[_trackId].namaPlatform = _namaPlatform;
        participants[_trackId].platform = _platform;
        histories[_trackId].push(
            History(
                "Data platform ditambahkan",
                block.timestamp,
                msg.sender
            )
        );

        emit ParticipantUpdated(_trackId, "Platform", _namaPlatform, _platform);
    }

    // =========================
    // AKTIFKAN STREAMING (onlyTrackOwner + D2)
    // =========================

    function activateStreaming(
        uint256 _trackId
    ) external onlyTrackOwner(_trackId) {
        require(
            tracks[_trackId].status == Status.REGISTERED,
            "Status track harus REGISTERED"
        );

        Participants storage p = participants[_trackId];
        require(
            p.artis != address(0) &&
                p.label != address(0) &&
                p.platform != address(0),
            "Semua pihak terkait harus diatur terlebih dahulu"
        );

        tracks[_trackId].status = Status.STREAMING_ACTIVE;

        histories[_trackId].push(
            History(
                "Streaming diaktifkan",
                block.timestamp,
                msg.sender
            )
        );

        emit StreamingActivated(_trackId, msg.sender);
    }

    // =========================
    // TAMBAH ROYALTY (onlyPlatform + D2)
    // =========================

    function addRoyalty(
        uint256 _trackId
    ) external payable onlyPlatform(_trackId) {
        require(
            tracks[_trackId].status == Status.STREAMING_ACTIVE ||
                tracks[_trackId].status == Status.ROYALTY_COLLECTED,
            "Streaming belum diaktifkan"
        );

        require(
            msg.value > 0,
            "Jumlah royalty harus lebih dari 0"
        );

        tracks[_trackId].saldoRoyalty += msg.value;
        tracks[_trackId].status = Status.ROYALTY_COLLECTED;

        histories[_trackId].push(
            History(
                "Royalty ditambahkan",
                block.timestamp,
                msg.sender
            )
        );

        emit RoyaltyAdded(_trackId, msg.sender, msg.value);
    }

    // =========================
    // DISTRIBUSI ROYALTY (CEI + nonReentrant + onlyLabel + D2)
    // =========================

    function distributeFunds(
        uint256 _trackId
    ) external nonReentrant onlyLabel(_trackId) {
        // 1. CHECKS
        require(
            tracks[_trackId].status == Status.ROYALTY_COLLECTED,
            "Royalty belum terkumpul untuk didistribusikan"
        );

        address label = participants[_trackId].label;
        address pencipta = participants[_trackId].pencipta;
        address artis = participants[_trackId].artis;

        require(
            pencipta != address(0),
            "Pencipta belum diatur"
        );

        require(
            artis != address(0),
            "Artis belum diatur"
        );

        uint256 totalRoyalty = tracks[_trackId].saldoRoyalty;

        require(
            totalRoyalty > 0,
            "Saldo royalty tidak tersedia"
        );

        // 2. EFFECTS
        uint256 bagianPencipta = (totalRoyalty * 50) / 100;
        uint256 bagianArtis = (totalRoyalty * 30) / 100;
        uint256 bagianLabel = totalRoyalty - bagianPencipta - bagianArtis;

        totalRoyaltyPencipta[_trackId] += bagianPencipta;
        totalRoyaltyArtis[_trackId] += bagianArtis;
        totalRoyaltyLabel[_trackId] += bagianLabel;

        tracks[_trackId].saldoRoyalty = 0;
        tracks[_trackId].status = Status.DISTRIBUTED;

        histories[_trackId].push(
            History(
                "Royalty didistribusikan",
                block.timestamp,
                msg.sender
            )
        );

        emit RoyaltyDistributed(
            _trackId,
            label,
            bagianPencipta,
            bagianArtis,
            bagianLabel
        );

        // 3. INTERACTIONS
        (bool success1, ) = payable(pencipta).call{
            value: bagianPencipta
        }("");
        require(success1, "Gagal mengirim ke pencipta");

        (bool success2, ) = payable(artis).call{
            value: bagianArtis
        }("");
        require(success2, "Gagal mengirim ke artis");

        (bool success3, ) = payable(label).call{
            value: bagianLabel
        }("");
        require(success3, "Gagal mengirim ke label");
    }

    // =========================
    // INFO LAGU
    // =========================

    function getTrackInfo(
        uint256 _trackId
    )
        external
        view
        trackExists(_trackId)
        returns (
            uint256,
            string memory,
            string memory,
            uint256,
            uint256,
            Status,
            uint256
        )
    {
        Track storage track = tracks[_trackId];
        return (
            track.trackId,
            track.songId,
            track.judulLagu,
            track.royaltyPerPlay,
            track.saldoRoyalty,
            track.status,
            track.timestamp
        );
    }

    // =========================
    // INFO PENCIPTA
    // =========================

    function getCreatorInfo(
        uint256 _trackId
    )
        external
        view
        trackExists(_trackId)
        returns (
            string memory,
            address
        )
    {
        return (
            participants[_trackId].namaPencipta,
            participants[_trackId].pencipta
        );
    }

    // =========================
    // INFO ARTIS
    // =========================

    function getArtistInfo(
        uint256 _trackId
    )
        external
        view
        trackExists(_trackId)
        returns (
            string memory,
            address
        )
    {
        return (
            participants[_trackId].namaArtis,
            participants[_trackId].artis
        );
    }

    // =========================
    // INFO LABEL
    // =========================

    function getLabelInfo(
        uint256 _trackId
    )
        external
        view
        trackExists(_trackId)
        returns (
            string memory,
            address
        )
    {
        return (
            participants[_trackId].namaLabel,
            participants[_trackId].label
        );
    }

    // =========================
    // INFO PLATFORM
    // =========================

    function getPlatformInfo(
        uint256 _trackId
    )
        external
        view
        trackExists(_trackId)
        returns (
            string memory,
            address
        )
    {
        return (
            participants[_trackId].namaPlatform,
            participants[_trackId].platform
        );
    }

    // =========================
    // TOTAL ROYALTY YANG SUDAH DIDISTRIBUSIKAN
    // =========================

    function getDistributedRoyalty(
        uint256 _trackId
    )
        external
        view
        trackExists(_trackId)
        returns (
            uint256 royaltyPencipta,
            uint256 royaltyArtis,
            uint256 royaltyLabel
        )
    {
        return (
            totalRoyaltyPencipta[_trackId],
            totalRoyaltyArtis[_trackId],
            totalRoyaltyLabel[_trackId]
        );
    }

    // =========================
    // HISTORY & PAGINASI (F2)
    // =========================

    function getHistory(
        uint256 _trackId
    )
        external
        view
        trackExists(_trackId)
        returns (History[] memory)
    {
        return histories[_trackId];
    }

    function getHistoryCount(
        uint256 _trackId
    )
        external
        view
        trackExists(_trackId)
        returns (uint256)
    {
        return histories[_trackId].length;
    }

    function getHistoryPaginated(
        uint256 _trackId,
        uint256 _offset,
        uint256 _limit
    )
        external
        view
        trackExists(_trackId)
        returns (History[] memory)
    {
        History[] storage list = histories[_trackId];
        uint256 total = list.length;
        if (_offset >= total || _limit == 0) {
            return new History[](0);
        }

        uint256 end = _offset + _limit;
        if (end > total) {
            end = total;
        }

        uint256 size = end - _offset;
        History[] memory page = new History[](size);
        for (uint256 i = 0; i < size; i++) {
            page[i] = list[_offset + i];
        }
        return page;
    }
}
