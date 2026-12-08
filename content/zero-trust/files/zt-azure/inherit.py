def reaches(assignment_scope, resource_id):
    a = assignment_scope.rstrip("/").lower().split("/")
    r = resource_id.rstrip("/").lower().split("/")
    return r[:len(a)] == a           # same path from the top: the role flows down

sub = "/subscriptions/1111"
rg = sub + "/resourceGroups/school-rg"
vm = rg + "/providers/Microsoft.Compute/virtualMachines/web1"
other = sub + "/resourceGroups/hr-rg"
for scope, target in [(sub, vm), (rg, vm), (rg, other), (vm, rg)]:
    print(f"assigned at ...{scope[-14:]:14}  target ...{target[-14:]:14} -> {reaches(scope, target)}")
