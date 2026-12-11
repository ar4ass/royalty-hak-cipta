// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

import "@openzeppelin/contracts/token/ERC721/IERC721Receiver.sol";

interface IRoyaltyHakCipta {
    function registerTrack(
        string memory _songId,
        string memory _judulLagu,
        string memory _namaPencipta,
        address _pencipta
    ) external;

    function distributeFunds(uint256 _trackId) external;

    function getTrackInfo(
        uint256 _trackId
    )
        external
        view
        returns (
            uint256,
            string memory,
            string memory,
            uint256,
            uint256,
            uint8,
            uint256
        );
}

contract AttackerRoyalty is IERC721Receiver {
    IRoyaltyHakCipta public target;
    uint256 public targetTrackId;

    bool public dataSudahTerisiSaatCallback;
    bool public reentrancyRegisterDitolak;
    bool public reentrancyDistributeDitolak;
    bool private sedangMenyerangDistribute;

    constructor(address _target) {
        target = IRoyaltyHakCipta(_target);
    }

    function serangRegisterTrack(
        string memory _songId,
        string memory _judulLagu,
        string memory _namaPencipta,
        address _pencipta
    ) external {
        target.registerTrack(_songId, _judulLagu, _namaPencipta, _pencipta);
    }

    function onERC721Received(
        address,
        address,
        uint256 tokenId,
        bytes calldata
    ) external override returns (bytes4) {
        // Verifikasi CEI: data track harus sudah terisi sebelum _safeMint memanggil callback ini
        try target.getTrackInfo(tokenId) returns (
            uint256 id,
            string memory,
            string memory,
            uint256,
            uint256,
            uint8,
            uint256
        ) {
            if (id == tokenId) {
                dataSudahTerisiSaatCallback = true;
            }
        } catch {
            dataSudahTerisiSaatCallback = false;
        }

        // Simulasi serangan reentrancy ke registerTrack
        try
            target.registerTrack(
                "HACK-001",
                "Lagu Palsu",
                "Penyerang",
                address(this)
            )
        {
            reentrancyRegisterDitolak = false;
        } catch {
            reentrancyRegisterDitolak = true;
        }

        return IERC721Receiver.onERC721Received.selector;
    }

    function serangDistributeFunds(uint256 _trackId) external {
        targetTrackId = _trackId;
        sedangMenyerangDistribute = true;
        target.distributeFunds(_trackId);
        sedangMenyerangDistribute = false;
    }

    receive() external payable {
        if (sedangMenyerangDistribute) {
            sedangMenyerangDistribute = false;
            // Simulasi serangan reentrancy ke distributeFunds saat menerima ETH
            try target.distributeFunds(targetTrackId) {
                reentrancyDistributeDitolak = false;
            } catch {
                reentrancyDistributeDitolak = true;
            }
        }
    }
}