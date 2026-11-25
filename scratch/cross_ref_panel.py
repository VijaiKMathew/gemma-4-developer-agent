import json

panel = json.load(open("configs/panel.json"))
solvable = set(json.load(open("configs/panel_solvable.json")))
discriminating = set(panel.get("discriminating", []))
always = set(panel.get("always", []))
never = set(panel.get("never", []))

disc_in_solvable = discriminating & solvable
disc_outside_solvable = discriminating - solvable

print(f"Total discriminating: {len(discriminating)}")
print(f"Disc in solvable: {len(disc_in_solvable)}")
print(f"Disc OUTSIDE solvable: {len(disc_outside_solvable)}")
print("\nDisc outside solvable:")
for tid in sorted(disc_outside_solvable):
    print(" ", tid)

