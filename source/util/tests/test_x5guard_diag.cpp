/* Host tests for x5Guard diagnostics: dedupe, caps, cleaning, report JSON. */
#include "test_harness.h"

#include "x5guard/diag_table.hpp"

#include <cstdio>
#include <string>

using namespace X5Guard::Diag;
using namespace X5Guard::Diag::Table;

namespace {

int Expect(const std::string &want, const std::string &got) {
  if (want == got)
    return 0;
  fprintf(stderr, "    want '%s'\n    got  '%s'\n", want.c_str(), got.c_str());
  return 1;
}

int test_dedupe() {
  Store store;
  TEST_ASSERT_TRUE(store.Note("OSK", Kind::Method, "A.B/1", true, "", 5) ==
                   Outcome::Hit);
  TEST_ASSERT_TRUE(store.Note("OSK", Kind::Method, "A.B/1", false, "first", 2500) ==
                   Outcome::FirstMiss);
  TEST_ASSERT_TRUE(store.Note("OSK", Kind::Method, "A.B/1", false, "second", 9000) ==
                   Outcome::Miss);
  /* same target, other kind or component: its own key */
  TEST_ASSERT_TRUE(store.Note("OSK", Kind::Field, "A.B/1", false, "", 0) ==
                   Outcome::FirstMiss);
  TEST_ASSERT_TRUE(store.Note("Pad", Kind::Method, "A.B/1", false, "", 0) ==
                   Outcome::FirstMiss);
  TEST_ASSERT_TRUE(store.Hits() == 1);
  TEST_ASSERT_TRUE(store.Misses() == 4);
  TEST_ASSERT_TRUE(store.MissingComponents() == "OSK, Pad");
  const std::string json = store.ReportJson(Context{});
  /* the hit came before the target's first miss: counted on the component */
  TEST_ASSERT_TRUE(json.find("\"what\":\"A.B/1\",\"misses\":2,\"hits\":0,"
                             "\"detail\":\"first\",\"last_detail\":\"second\","
                             "\"first_s\":2}") != std::string::npos);
  return 0;
}

int test_caps() {
  Store store;
  /* hits of targets that never missed take no slot */
  for (size_t i = 0; i < 3 * kMaxKeys; ++i)
    TEST_ASSERT_TRUE(store.Note("H", Kind::Symbol, std::to_string(i), true, "", 0) ==
                     Outcome::Hit);
  for (size_t i = 0; i < kMaxKeys; ++i)
    TEST_ASSERT_TRUE(store.Note("C", Kind::Symbol, std::to_string(i), false, "", 0) ==
                     Outcome::FirstMiss);
  TEST_ASSERT_TRUE(store.Note("C", Kind::Symbol, "new", false, "", 0) ==
                   Outcome::Full);
  TEST_ASSERT_TRUE(store.Note("C", Kind::Symbol, "new2", false, "", 0) ==
                   Outcome::Dropped);
  /* known keys still count past the cap, hits included */
  TEST_ASSERT_TRUE(store.Note("C", Kind::Symbol, "0", true, "", 0) ==
                   Outcome::Hit);
  TEST_ASSERT_TRUE(store.Note("C", Kind::Symbol, "0", false, "", 0) ==
                   Outcome::Miss);
  TEST_ASSERT_TRUE(store.Overflow() == 2);
  TEST_ASSERT_TRUE(store.Hits() == 3 * kMaxKeys + 1);
  TEST_ASSERT_TRUE(store.Misses() == kMaxKeys + 3);

  TEST_ASSERT_TRUE(store.FeatureOff("Font", "no file") == Off::First);
  TEST_ASSERT_TRUE(store.FeatureOff("Font", "no file") == Off::Known);
  TEST_ASSERT_TRUE(store.FeatureOff("Font", "bad glyph") == Off::Added);
  for (size_t i = 0; i < kMaxOffReasons; ++i)
    store.FeatureOff("Font", std::to_string(i));
  TEST_ASSERT_TRUE(store.FeatureOff("Font", "more") == Off::Known);
  return 0;
}

int test_clean() {
  int bad = 0;
  bad += Expect("ab c", Clean("a\nb\x01 c\x7f"));
  bad += Expect("a?b", Clean("a\xff" "b"));
  bad += Expect("\xC3\xA9", Clean("\xC3\xA9"));
  /* a truncated character is not valid UTF-8 */
  bad += Expect("x?", Clean("x\xC3"));
  bad += Expect(std::string(kMaxDetail, 'x'), Clean(std::string(500, 'x')));
  /* the cap never splits a character */
  const std::string cut = Clean("ab\xC3\xA9", 3);
  bad += Expect("ab", cut);
  return bad;
}

int test_json_escape() {
  int bad = 0;
  bad += Expect("\"a\\\"b\\\\c\\u000a\"", JsonString("a\"b\\c\n"));
  bad += Expect("\"\xC3\xA9\"", JsonString("\xC3\xA9"));
  return bad;
}

int test_report_order() {
  Store store;
  store.Note("Zeta", Kind::Method, "z", true, "", 0);
  store.Note("Alpha", Kind::Class, "a", true, "", 0);
  store.Note("Mid", Kind::Pattern, "p2", false, "no \"lea\"", 61000);
  store.Note("Mid", Kind::Class, "c1", false, "", 0);
  store.Note("Mid", Kind::Pattern, "p1", false, "", 0);
  store.FeatureOff("Off", "pattern missing");
  Context context;
  context.hen = "0.04r";
  context.firmware = "13.42";
  context.model = "CFI-1216A";
  context.uptime_s = 90;
  const std::string json = store.ReportJson(context);
  const std::string want =
      "{\"schema\":1,\"hen\":\"0.04r\",\"firmware\":\"13.42\","
      "\"model\":\"CFI-1216A\",\"uptime_s\":90,\"hits\":2,\"misses\":3,"
      "\"overflow\":0,\"components\":["
      "{\"name\":\"Mid\",\"hits\":0,\"misses\":3,\"features_off\":[],\"missing\":["
      "{\"kind\":\"Class\",\"what\":\"c1\",\"misses\":1,\"hits\":0,\"detail\":\"\",\"first_s\":0},"
      "{\"kind\":\"Pattern\",\"what\":\"p1\",\"misses\":1,\"hits\":0,\"detail\":\"\",\"first_s\":0},"
      "{\"kind\":\"Pattern\",\"what\":\"p2\",\"misses\":1,\"hits\":0,"
      "\"detail\":\"no \\\"lea\\\"\",\"first_s\":61}]},"
      "{\"name\":\"Off\",\"hits\":0,\"misses\":0,\"features_off\":[\"pattern missing\"],"
      "\"missing\":[]},"
      "{\"name\":\"Alpha\",\"hits\":1,\"misses\":0,\"features_off\":[],\"missing\":[]},"
      "{\"name\":\"Zeta\",\"hits\":1,\"misses\":0,\"features_off\":[],\"missing\":[]}"
      "]}\n";
  return Expect(want, json);
}

} // namespace

extern "C" int test_x5guard_diag_suite(void) {
  int failures = 0;
  failures += onion_test_run("x5guard_diag.dedupe", test_dedupe);
  failures += onion_test_run("x5guard_diag.caps", test_caps);
  failures += onion_test_run("x5guard_diag.clean", test_clean);
  failures += onion_test_run("x5guard_diag.json_escape", test_json_escape);
  failures += onion_test_run("x5guard_diag.report_order", test_report_order);
  return failures;
}
