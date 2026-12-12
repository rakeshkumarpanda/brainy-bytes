function reaches(assignmentScope, resourceId) {
  const a = assignmentScope.replace(/\/$/, "").toLowerCase().split("/");
  const r = resourceId.replace(/\/$/, "").toLowerCase().split("/");
  return a.every((part, i) => r[i] === part); // same path from the top: the role flows down
}

const sub = "/subscriptions/1111";
const rg = sub + "/resourceGroups/school-rg";
const vm = rg + "/providers/Microsoft.Compute/virtualMachines/web1";
const other = sub + "/resourceGroups/hr-rg";
for (const [scope, target] of [[sub, vm], [rg, vm], [rg, other], [vm, rg]]) {
  const cap = reaches(scope, target) ? "True" : "False";
  console.log(`assigned at ...${scope.slice(-14).padEnd(14)}  target ...${target.slice(-14).padEnd(14)} -> ${cap}`);
}
