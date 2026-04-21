import { runAiPerceptionApiTests, runApiTests, runApiMutationTests, runReminderConfigApiTests } from "./api.test.js";
import { runLocalAuthTests } from "./app.test.js";
import { runDemoTests } from "./demo.test.js";
import { runReminderDebugTests } from "./reminder-debug.test.js";
import { runTimelineTests, runUtilsTests } from "./timeline.test.js";

async function main() {
  runApiTests();
  runLocalAuthTests();
  runReminderDebugTests();
  await runReminderConfigApiTests();
  await runApiMutationTests();
  await runAiPerceptionApiTests();
  await runDemoTests();
  runTimelineTests();
  runUtilsTests();
  console.log("ui tests passed");
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
