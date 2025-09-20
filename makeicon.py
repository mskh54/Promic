# from rembg import remove
from PIL import Image
import os

# ===== تنظیم مسیر فایل‌ها =====
input_path = "output.png"        # عکس اصلی با بک‌گراند
output_png = "output.png"  # خروجی PNG با بک‌گراند شفاف
output_ico = "app_icon.ico"        # خروجی ICO برای PyInstaller

# ===== حذف بک‌گراند =====
# input_image = Image.open(input_path)
# output_image = remove(input_image)
# output_image.save(output_png)
# print(f"✅ بک‌گراند حذف شد و ذخیره شد: {output_png}")

# ===== تبدیل به ICO =====
# سایزهای متداول آیکون: 16x16, 32x32, 48x48, 64x64, 128x128, 256x256
sizes = [(256,256)]
ico_image = Image.open(output_png)
ico_image.save(output_ico, format='ICO', sizes=sizes)
print(f"✅ فایل ICO ساخته شد: {output_ico}")
