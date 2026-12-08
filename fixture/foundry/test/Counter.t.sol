// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

import {Counter} from "../src/Counter.sol";

// No forge-std: a revert fails the test, which is all this fixture needs.
contract CounterTest {
    function test_Increment() public {
        Counter c = new Counter();
        c.increment();
        require(c.number() == 1, "expected 1");
    }

    function testFuzz_Increment(uint8 n) public {
        Counter c = new Counter();
        for (uint256 i; i < n % 4; i++) {
            c.increment();
        }
        require(c.number() == n % 4, "wrong count");
    }
}
