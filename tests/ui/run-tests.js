import { runApiTests, runApiMutationTests } from "./api.test.js";
import { runDemoTests } from "./demo.test.js";
import { runTimelineTests, runUtilsTests } from "./timeline.test.js";

async function main() {
  runApiTests();
  await runApiMutationTests();
  await runDemoTests();
  runTimelineTests();
  runUtilsTests();
  console.log("ui tests passed");
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
