pyinstaller --onefile --windowed ^
--icon="test_images\app_icon.ico" ^
--add-data "test_images;test_images" ^
--add-data "Data_Base;Data_Base" ^
--add-data "bin;bin" ^
--collect-all esptool ^
--hidden-import=esptool ^
--hidden-import=serial.tools.list_ports ^
Promic.py
