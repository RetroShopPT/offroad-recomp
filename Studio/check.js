// Exact per-game launcher contract. No installed game is needed.
const assert = require("node:assert/strict");
const game = process.env.UC_FIXTURE
  ? JSON.parse(Buffer.from(process.env.UC_FIXTURE,"base64"))
  : require("./game.json");

assert.equal(game.key, "offroad");
assert.equal(game.bundle, "local.offroad.recomp.hd171");
assert.equal(game.app, "Super Off Road Ultimate Mac Edition.app");
assert.equal(game.support, "Super Off Road HD");
assert.equal(new Set(game.profiles.map(p => p.label)).size, 3);
assert.deepEqual(game.profiles.map(p => p.args), [
  [
    "--edition-index",
    "0",
    "5"
  ],
  [
    "--edition-index",
    "0",
    "4"
  ],
  [
    "--edition-index",
    "0",
    "1"
  ]
]);
console.log("PASS",process.platform,process.arch,game.key,"one bundle, three profiles");
