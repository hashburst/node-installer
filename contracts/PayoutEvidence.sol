// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @notice Evidence registry only; does not transfer or custody funds.
contract PayoutEvidence {
    address public immutable recorder;
    mapping(bytes32 => bytes32) public evidence;
    event Recorded(bytes32 indexed payoutId, bytes32 indexed network, bytes32 txId, uint256 outputIndex, bytes32 asset, bytes32 recipientCommitment, uint256 amountAtomic, bytes32 proof);
    constructor(address authorizedRecorder) {
        require(authorizedRecorder != address(0), "zero recorder");
        recorder = authorizedRecorder;
    }
    function record(bytes32 network, bytes32 txId, uint256 outputIndex, bytes32 asset, bytes32 recipientCommitment, uint256 amountAtomic, bytes32 proof) external {
        require(msg.sender == recorder, "unauthorized");
        require(network != bytes32(0) && txId != bytes32(0) && asset != bytes32(0) && recipientCommitment != bytes32(0) && amountAtomic > 0 && proof != bytes32(0), "invalid evidence");
        bytes32 id = keccak256(abi.encode(network, txId, outputIndex, asset));
        require(evidence[id] == bytes32(0), "duplicate");
        evidence[id] = keccak256(abi.encode(recipientCommitment, amountAtomic, proof));
        emit Recorded(id, network, txId, outputIndex, asset, recipientCommitment, amountAtomic, proof);
    }
}
