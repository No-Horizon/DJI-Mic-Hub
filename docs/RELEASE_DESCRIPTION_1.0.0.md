# DJI Mic Hub 1.0.0

The consolidated Windows release of DJI Mic Hub for DJI Mic Mini 2S.

## Highlights

- USB connection to the DJI Mic Mini 2S receiver with device-identity verification. Bluetooth is not used for application control.
- Receiver audio modes and receiver settings, including Safety Track, clipping control, Auto Off, camera-follow behavior and Plug-Free External Speaker.
- Four TX address slots with transmitter images, live status, battery and input-level monitoring, individual gain and Voice Tone controls, and shared transmitter-group options.
- Restored TX card headers: each transmitter card now visibly shows its product image, TX slot name and connection state.
- Internal recording controls, supported recording options, REC Stop Lock and receiver-reported storage/capacity information.
- WAV browser for transmitter storage mounted by Windows over USB: browse, sort, play when Qt Multimedia is available, copy, rename and permanently delete selected recordings. Memory formatting is a separate confirmed action.
- English-default / Russian language selection, dark/light themes, JSON configuration import/export, decoded state, USB diagnostics and reconnect recovery.

## Storage limitation

Wireless access to Mini 2S transmitter storage through the receiver or the TX–RX radio link is not implemented. The storage browser only works with a volume mounted by Windows over USB. Back up important recordings before rename or delete operations.

## Compatibility

Windows 11 x64 is the only platform with physical receiver testing for this release. Other DJI Mic models and non-Windows systems are not claimed to be supported. TX3/TX4 address slots are implemented and covered by protocol tests, but simultaneous operation with four physical transmitters has not been fully hardware-verified.

## Downloads

- `DJI-Mic-Hub-v1.0.0-Setup.exe` — Windows installer with English/Russian license pages.
- `DJI-Mic-Hub-v1.0.0-portable.zip` — complete portable `onedir` folder.
- `DJI-Mic-Hub-v1.0.0-source.zip` — source code and build scripts.
- `SHA256SUMS.txt` — SHA-256 checksums for the release assets.

## License

Original DJI Mic Hub components are distributed under the Limited Proprietary Source-Available License 1.0.0. Non-commercial use and free redistribution are allowed only under its terms. Commercial/business use, paid distribution or monetization requires the Rights Holder's prior written permission. Third-party components retain their own licenses and notices.

---

# DJI Mic Hub 1.0.0

Сводный релиз DJI Mic Hub для Windows и DJI Mic Mini 2S.

## Основные возможности

- Подключение к приёмнику DJI Mic Mini 2S по USB с проверкой идентичности устройства. Bluetooth для управления приложением не используется.
- Аудиорежимы RX и настройки приёмника: Safety Track, Clipping Control, Auto Off, питание вслед за камерой и Plug-Free External Speaker.
- Четыре адресных слота TX с изображениями передатчиков, мониторингом состояния, батареи и входного уровня, индивидуальными усилением и Voice Tone, а также общими настройками группы передатчиков.
- Восстановлены заголовки карточек TX: в каждой карточке отображаются изображение передатчика, номер TX и состояние подключения.
- Управление внутренней записью, доступные настройки записи, REC Stop Lock и сведения о памяти/ёмкости, сообщаемые приёмником.
- WAV-браузер для памяти передатчиков, смонтированной Windows по USB: просмотр, сортировка, воспроизведение при наличии Qt Multimedia, копирование, переименование и безвозвратное удаление выбранных записей. Форматирование памяти — отдельное действие с подтверждением.
- Английский язык по умолчанию с переключением на русский, светлая/тёмная темы, импорт/экспорт JSON, декодированное состояние, USB-диагностика и восстановление подключения.

## Ограничение хранилища

Беспроводной доступ к памяти TX Mini 2S через RX или радиоканал TX–RX не реализован. Браузер файлов работает только с накопителем, который Windows смонтировала по USB. Перед переименованием или удалением сделай резервную копию нужных записей.

## Совместимость

Windows 11 x64 — единственная платформа, на которой для этого релиза проводилась аппаратная проверка приёмника. Поддержка других моделей DJI Mic и не-Windows систем не заявляется. Адресные слоты TX3/TX4 реализованы и покрыты протокольными тестами, но одновременная работа с четырьмя физическими передатчиками не прошла полную аппаратную проверку.

## Файлы релиза

- `DJI-Mic-Hub-v1.0.0-Setup.exe` — установщик Windows с лицензиями на русском и английском языках.
- `DJI-Mic-Hub-v1.0.0-portable.zip` — полный portable-комплект `onedir`.
- `DJI-Mic-Hub-v1.0.0-source.zip` — исходный код и скрипты сборки.
- `SHA256SUMS.txt` — контрольные SHA-256 суммы файлов релиза.

## Лицензия

Оригинальные компоненты DJI Mic Hub распространяются по Ограниченной проприетарной лицензии с доступным исходным кодом 1.0.0. Некоммерческое использование и бесплатное распространение разрешены только в рамках её условий. Коммерческое/деловое использование, платное распространение и монетизация требуют предварительного письменного разрешения Правообладателя. Сторонние компоненты сохраняют собственные лицензии и уведомления.
