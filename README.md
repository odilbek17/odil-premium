# ODIL PREMIUM
## Taxi Park Management System

### Texnologiyalar
- Python 3.13
- Aiogram 3
- SQLAlchemy
- SQLite
- Flask

### Botni ishga tushirish
```powershell
python -m bot.main
```

### Admin panelni ishga tushirish
```powershell
python -m admin_panel.app
```

Brauzer: http://127.0.0.1:5000

### Telegram administrator buyruqlari
- /admin
- /drivers
- /cars
- /approve ID
- /reject ID
- /setbalance ID SUMMA
- /addcharge ID SUMMA IZOH
- /addpayment ID SUMMA IZOH
- /finance
- /report

Musbat balans haydovchining park oldidagi qarzini bildiradi.
To‘lov kiritilganda balans kamayadi.

Bu tizim Yandex Pro bilan avtomatik integratsiya qilinmagan.
Safar va tushum ma’lumotlari hozircha avtomatik olinmaydi.
