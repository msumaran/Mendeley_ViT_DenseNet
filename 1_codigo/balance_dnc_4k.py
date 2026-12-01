"""
Balancea DataSetNotClean a 4,000 Fresco + 4,000 NoFresco = 8,000 total.
  Fresco (HF+F):   3,084 → 4,000  (+916,  x1.30)
  NoFresco (NF):   1,306 → 4,000  (+2,694, x3.06)

Ambas clases se augmentan proporcionalmente por especie.
Salida: DataSetNotClean_4k/
"""

import os, cv2, shutil, numpy as np
from PIL import Image, ImageEnhance, ImageFilter

SEED   = 42
SRC    = "DataSetNotClean"
DST    = "DataSetNotClean_4k"
TARGET = 4000   # por clase binaria

np.random.seed(SEED)


def augment_img(img_bgr, rng):
    pil = Image.fromarray(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB))
    if rng.random() < 0.5:
        pil = pil.transpose(Image.FLIP_LEFT_RIGHT)
    if rng.random() < 0.3:
        pil = pil.transpose(Image.FLIP_TOP_BOTTOM)
    angle = rng.uniform(-20, 20)
    pil = pil.rotate(angle, resample=Image.BILINEAR, fillcolor=(128, 128, 128))
    pil = ImageEnhance.Brightness(pil).enhance(rng.uniform(0.75, 1.25))
    pil = ImageEnhance.Contrast(pil).enhance(rng.uniform(0.80, 1.20))
    pil = ImageEnhance.Color(pil).enhance(rng.uniform(0.80, 1.20))
    if rng.random() < 0.35:
        pil = pil.filter(ImageFilter.GaussianBlur(radius=rng.uniform(0.3, 1.0)))
    return cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)


def get_originals(folder):
    return sorted([
        os.path.join(folder, f)
        for f in os.listdir(folder)
        if f.upper().endswith(('.JPG', '.JPEG', '.PNG'))
        and not f.startswith('.')
        and '_aug' not in f
    ])


def augment_to_target(src_folder, dst_folder, target_n, seed_base=0):
    os.makedirs(dst_folder, exist_ok=True)
    originals = get_originals(src_folder)
    n_orig = len(originals)

    for p in originals:
        d = os.path.join(dst_folder, os.path.basename(p))
        if not os.path.exists(d):
            shutil.copy2(p, d)

    n_needed = target_n - n_orig
    if n_needed <= 0:
        print(f"    {n_orig} imgs (ya >= target {target_n})")
        return n_orig

    rng = np.random.default_rng(seed_base)
    aug_idx = 0
    for i in range(n_needed):
        src = originals[i % n_orig]
        img = cv2.imread(src)
        if img is None:
            continue
        aug = augment_img(img, rng)
        base = os.path.splitext(os.path.basename(src))[0]
        out_name = f"{base}_aug{aug_idx:04d}.jpg"
        cv2.imwrite(os.path.join(dst_folder, out_name), aug,
                    [cv2.IMWRITE_JPEG_QUALITY, 82])
        aug_idx += 1

    total = n_orig + aug_idx
    print(f"    {n_orig} orig + {aug_idx} aug = {total} (target={target_n})")
    return total


if __name__ == "__main__":
    print(f"=== Balanceando DNC → {TARGET}+{TARGET}={TARGET*2} ===\n")

    fresco_total = nofresh_total = 0
    fresco_folders = {}
    nofresh_folders = {}

    for folder in sorted(os.listdir(SRC)):
        fp = os.path.join(SRC, folder)
        if not os.path.isdir(fp) or folder.startswith('.'): continue
        cu = folder.strip().upper()
        imgs = [f for f in os.listdir(fp)
                if f.upper().endswith(('.JPG','.JPEG','.PNG')) and '_aug' not in f]
        n = len(imgs)
        if 'NOT FRESH' in cu:
            nofresh_total += n
            nofresh_folders[folder] = n
        elif 'FRESH' in cu:
            fresco_total += n
            fresco_folders[folder] = n

    print(f"Fresco (HF+F):  {fresco_total}  → {TARGET}  (factor x{TARGET/fresco_total:.2f})")
    print(f"NoFresco (NF):  {nofresh_total}  → {TARGET}  (factor x{TARGET/nofresh_total:.2f})")
    print()

    def distribute_exact(folders_dict, total_orig, target, seed_start):
        items = list(folders_dict.items())
        targets = [round(target * n / total_orig) for _, n in items]
        # corregir diferencia de redondeo en última carpeta
        diff = target - sum(targets)
        targets[-1] += diff
        out = 0
        for (folder, n_orig), t in zip(items, targets):
            print(f"  {folder}: {n_orig} → {t}")
            out += augment_to_target(
                os.path.join(SRC, folder),
                os.path.join(DST, folder),
                t, seed_base=seed_start)
            seed_start += 100
        return out

    print("Augmentando carpetas Fresco:")
    f_out = distribute_exact(fresco_folders, fresco_total, TARGET, seed_start=0)

    print("\nAugmentando carpetas Not Fresh:")
    nf_out = distribute_exact(nofresh_folders, nofresh_total, TARGET, seed_start=500)

    print(f"\nRESULTADO {DST}:")
    print(f"  Fresco:   {f_out}")
    print(f"  NoFresco: {nf_out}")
    print(f"  Ratio:    {max(f_out,nf_out)/min(f_out,nf_out):.3f}x")
    print(f"  Total:    {f_out+nf_out}")
