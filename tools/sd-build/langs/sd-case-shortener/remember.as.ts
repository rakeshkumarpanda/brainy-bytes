//== starter
function keep(status: number, cacheControl: string): number | null {
  // your code here. null means no limit
  return 0;
}
//== solution
function keep(status: number, cacheControl: string): number | null {
  const parts = cacheControl.split(",").map((part) => part.trim().toLowerCase());
  if (parts.includes("no-store") || parts.includes("no-cache")) return 0;
  const age = parts.find((part) => part.startsWith("max-age="));
  if (age !== undefined) return Number(age.slice("max-age=".length));
  return status === 301 || status === 308 ? null : 0;
}
//== tests
keep(301, "")
keep(302, "")
keep(302, "private, max-age=90")
keep(301, "no-store")
keep(308, "max-age=0")
keep(301, "Public, Max-Age=60")
