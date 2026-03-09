'''
correction, this script inputs total kebutuhan rail secara total, misalnya perlu rail 2000cm
sedangkan harusnya input nya juga ada total kebutuhan rail length, dan perlu berapa banyak
misalnya array PV 20 panel jadi perlu rail 22m x 2 x 20 string = 22m x 40 qty, jadi output nya itu lebih detail

'''
'''
# Input stok rail
stock = {}
print("=== INPUT STOCK RAIL ===")
for r in rail_sizes:
    stock[r] = int(input(f"Jumlah stock rail {r} cm: "))

# Input kebutuhan untuk project
needed = int(input("\nPanjang rail yang dibutuhkan (cm): "))

used = {r: 0 for r in rail_sizes}
cut_details = []
remaining = needed

print("\n=== PROSES PERHITUNGAN ===")

#   1) pakai rail terbesar yang muat penuh, rail kecil gaboleh dipake kalo rail yang lebih gede masi ada stocknya
for i, size in enumerate(rail_sizes):

    while stock[size] > 0:

        bigger_exists = any(stock[s] > 0 for s in rail_sizes[:i])

        # rail kecil TIDAK BOLEH dipakai jika masih ada rail besar tersedia
        if bigger_exists and size < remaining:
            break

        # jika rail ini muat penuh untuk remaining
        if remaining >= size:
            used[size] += 1
            stock[size] -= 1
            remaining -= size
            print(f"Pakai 1 rail {size} cm → sisa {remaining} cm")

        else:
            break

#   2) kalo masih ada sisa, ambil rail terbesar yg tersisa lalu potong. jangan ambil rail kecil
if remaining > 0:

    # cari rail terbesar yg masih ada di stock
    bigger_options = [s for s in rail_sizes if stock[s] > 0]

    if bigger_options:
        best = bigger_options[0]    

        used[best] += 1
        stock[best] -= 1

        waste = best - remaining
        cut_details.append((best, remaining, waste))

        print(f"\nAmbil 1 rail {best} cm dan POTONG {remaining} cm")
        print(f"Sisa (waste) = {waste} cm")

        remaining = 0
    else:
        print("\n⚠ Stock rail tidak cukup untuk memenuhi kebutuhan")

#   HASIL AKHIR
print("\n=== HASIL AKHIR ===")
total_bars = 0
for size in rail_sizes:
    if used[size] > 0:
        print(f"Rail {size} cm : {used[size]} batang")
        total_bars += used[size]

# splice
if cut_details:
    print("\n=== DETAIL PEMOTONGAN ===")
    for size, cut_len, waste in cut_details:
        print(f"- Rail {size} cm dipotong {cut_len} cm → sisa {waste} cm")

# total splice kits
print(f"\nTotal batang rail dipakai : {total_bars}")
print(f"Jumlah splice kit (batang - 1): {max(total_bars - 1, 0)}")
'''


# Total PV mounting rail sizes (sorted descending for greedy largest-first)
rail_sizes = [4200, 3200, 2420, 1800, 1670, 1400, 500]

# Hard-coded total available stock railing PV in warehouse
stock = {
    4200: 10,  # rail 4200mm ada 10 batang
    3200: 15,
    2420: 20,
    1800: 25,
    1670: 30,
    1400: 40,
    500: 50
}

# Desired lengths and quantities for the project
# Key: required total length per long rail (mm), Value: quantity of such long rails needed
desired_lengths = {
    22000: 40,  # butuh 40 batang rail dengan panjang total 22000mm (22m) each
    11000: 20,  # butuh 20 batang rail dengan panjang total 11000mm (11m) each
}

# Minimum length for a leftover to be considered usable and added back to inventory (mm)
MIN_USABLE_LEFTOVER = 500  # adjust as needed (e.g., shortest practical rail piece)

# ────────────────────────────────────────────────────────────────
# Prepare: sort rail_sizes descending if not already
rail_sizes.sort(reverse=True)

# Working copy of available stock
available = stock.copy()

# Track results
total_splice_kits = 0
total_discarded_waste = 0  # mm of waste too short to reuse
cutting_plan = []  # list of dicts, one per long rail: {'required': L, 'pieces': [sizes], 'splices': N, 'waste': W}
updated_sizes = set(rail_sizes)  # to track if new sizes added

# Process each type of desired long rail
for req_length, qty in desired_lengths.items():
    for _ in range(qty):
        # Build one long rail of req_length
        pieces = []
        remaining = req_length
        local_waste = 0  # waste for this long rail

        while remaining > 0:
            placed = False

            # Try to use the largest whole piece <= remaining
            for size in rail_sizes:
                if size <= remaining and available.get(size, 0) > 0:
                    pieces.append(size)
                    available[size] -= 1
                    remaining -= size
                    placed = True
                    break

            if not placed:
                # No whole piece fits — cut the smallest possible stock > remaining
                cut_size = None
                for size in rail_sizes:
                    if size > remaining and available.get(size, 0) > 0:
                        cut_size = size
                        break  # take the smallest such (to min waste), but since sorted desc, reverse loop

                if cut_size is None:
                    print(f"ERROR: Cannot fulfill remaining {remaining} mm for {req_length} mm rail — insufficient stock!")
                    break

                # Cut it
                pieces.append(remaining)  # the used cut length
                waste = cut_size - remaining
                available[cut_size] -= 1

                if waste >= MIN_USABLE_LEFTOVER:
                    # Add back to inventory
                    if waste in available:
                        available[waste] += 1
                    else:
                        available[waste] = 1
                        rail_sizes.append(waste)
                        rail_sizes.sort(reverse=True)  # keep sorted
                        updated_sizes.add(waste)
                else:
                    # Discarded
                    local_waste += waste
                    total_discarded_waste += waste

                remaining = 0
                placed = True

        if remaining > 0:
            # Couldn't complete — skip or handle
            continue

        # Calculate splices: for N pieces, need (N-1) splice kits to connect them
        # Note: if user meant N kits, change to len(pieces)
        splices = max(0, len(pieces) - 1)
        total_splice_kits += splices

        # Record
        cutting_plan.append({
            'required': req_length,
            'pieces': pieces,
            'splices': splices,
            'waste': local_waste
        })

# ────────────────────────────────────────────────────────────────
# Summarize
print("═" * 70)
print("PV RAIL CUTTING & SPLICING PLAN SUMMARY")
print("═" * 70)

total_rails_used = sum(stock[s] - available.get(s, 0) for s in stock)
total_fulfilled = len(cutting_plan)
total_requested = sum(desired_lengths.values())

print(f"Total long rails fulfilled: {total_fulfilled} / {total_requested}")
print(f"Total splice kits needed: {total_splice_kits}")
print(f"Total discarded waste (< {MIN_USABLE_LEFTOVER} mm): {total_discarded_waste:,} mm")
print(f"Total stock rails used: {total_rails_used}")

print("\nUpdated inventory after operations:")
for size in sorted(available, reverse=True):
    if available[size] > 0:
        print(f"  {size:4} mm : {available[size]:3} pcs")

print("\nSample cutting plans (first 5):")
for plan in cutting_plan[:5]:
    print(f"- {plan['required']:5} mm rail: pieces {plan['pieces']} → {plan['splices']} splices, {plan['waste']} mm waste")

if total_fulfilled == total_requested:
    print("\nSUCCESS — all required long rails can be built from current stock!")
else:
    print("\nWARNING — some rails could not be fulfilled. Check stock.")