//== starter
static String decide(Integer age, int soft, int hard, boolean lockFree, boolean dbOk) {
    // your code here. age is null when there is no copy
    return "";
}
//== solution
static String decide(Integer age, int soft, int hard, boolean lockFree, boolean dbOk) {
    if (age != null && age < soft) return "fresh";
    if (age != null && age < hard) return lockFree && dbOk ? "old and renew" : "old";
    if (!dbOk) return "error";
    return lockFree ? "build" : "wait";
}
//== tests
decide(10, 60, 600, true, true)
decide(90, 60, 600, true, true)
decide(90, 60, 600, true, false)
decide(null, 60, 600, false, true)
decide(700, 60, 600, true, false)
decide(600, 60, 600, true, true)
