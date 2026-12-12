# Криптоланг. Что выдаёт форма слова?

Сначала открой [презентацию](Kryptolang.pptx) в режиме докладчика. Заметки к 11 слайдам рассчитаны примерно на восемь минут выступления. [PDF со слайдами](Kryptolang-slides.pdf) пригодится, если на компьютере нет PowerPoint. Если работаешь из архива, распакуй его полностью и открой папку `talk`. Всё для выступления работает без интернета.

## Текст и демонстрации

- [Доклад в Word](Kryptolang.docx) можно править. [PDF на восьми страницах](Kryptolang.pdf) удобно печатать. [Исходный текст](Report.md) содержит те же таблицы и ссылки на литературу.
- [Памятка для печати](Defense.pdf) содержит демонстрацию, тайминг и ответы на семь вопросов, включая смысл двух бит и ограничения опыта. Из [текстовой версии](Defense.md) можно скопировать код.
- На слайде 4 открой [опыт с двумя фразами](demo.html). Предложи аудитории отличить `go go` от `go do`. Для слайда 11 пригодится замена одной гласной. Примеры на странице вычислены заранее.
- На слайде 9 открой [прослушивание](listen.html). Нужны соседние `examples.js` и `audio/`. Выбери `flarn` и послушай все четыре варианта. Для короткого выступления можно отдельно включить [запись четырёх вариантов подряд](flarn.wav).
- На слайде 10 попроси определить профиль по `resobu`. Само написание подходит всем четырём. Ударение `re-so-BU` оставляет только `final`.

На слайдах 1–8 и 11 используется Syllabic. В новом режиме Phonetic написания другие, поскольку меняются алфавит и ключевые метки. Опыт с повторением и замена маркера работают в обоих режимах.

## Повторить расчёты

Понадобится Python 3.10 или новее. Из корня проекта в PowerShell выполни первые две команды, если окружение ещё не подготовлено. Все опыты используют локальные данные. Ключ демонстрации `kryptolang-demo` публичный.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m kl3_lab.defense
.\.venv\Scripts\python.exe -m kl3_lab --productive
.\.venv\Scripts\python.exe -m kl3_lab --syllabic
.\.venv\Scripts\python.exe -m kl3_lab --phonetic
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

Команда `defense` сначала показывает открытые переводы, затем проверяет реальный пакет KL2. Сравнение длин пакетов в остальных опытах использует математическую модель. Все значения модели относятся к отправке одного слова в пакете. KL3 не реализует шифрование целого сообщения.

Подробные результаты [сохранены в JSON](results.json). Этой командой можно сверить их с новым запуском без перезаписи файлов.

```powershell
.\.venv\Scripts\python.exe -c "import json, pathlib; from kl3_lab.profile_study import run_profiles; print(run_profiles() == json.loads(pathlib.Path('talk/results.json').read_bytes()))"
```

В той же версии Python при совпадении увидишь `True`. При отличиях проверь числа с плавающей точкой и версии исходных корпусов. Для вывода всех полей в терминал используй `python -m kl3_lab --phonetic --json` в активном окружении.

| Поле JSON | Как читать |
|---|---|
| `english` и `profiles.*.lengths` | Длины английских и искусственных слов в трёх выборках |
| `profiles.*.family` и `role` | Для пар слов указаны верные совпадения, ложные совпадения и пропуски |
| `packet`, `padding` и `inventory_padding` внутри профиля | Размеры и различимость пар до и после дополнения. Шаг 1 означает исходный размер |
| `recognition.keys` и `batches` | 64 публичных ключа и разбиение 170 основ на 10 групп |
| `channels.spelling` и `channels.stress` внутри `recognition` | Только запись или запись с точным местом ударения |
| `unique` и `remaining` | Сколько раз остался один кандидат и как распределились размеры множеств кандидатов |
| `uniform_guess_success` | Среднее обратное число оставшихся профилей при случайном выборе из них |
| `lower_bound_bits` и `profile_bits` | Нижняя оценка по числу кандидатов и эмпирическая взаимная информация между истинным профилем и набором кандидатов |

Доли на слайде 10 вычислены как `unique / trials`. Все профили представлены поровну. Берутся первые 16 ключей для каждого результата автоматического выбора. В каждой из десяти групп прогоняются пересекающиеся префиксы из 1, 2, 4, 8 и 16 слов. Уровни выборки зависимы. В статистике нет распознавания аудиофайлов, подбора пароля или восстановления секретного ключа.

## Поменять звучание

```powershell
.\.venv\Scripts\python.exe -m kl3_lab --phonetic --lemma flarn
.\.venv\Scripts\python.exe -m kl3_lab --phonetic penult --text "I went. She flarned."
.\.venv\Scripts\python.exe -m kl3_lab --phonetic --lemma go --ask-key
```

В режиме `auto` ключ выбирает профиль. Можно зафиксировать `initial`, `penult`, `final` или `heavy` самостоятельно. Для эксперимента используй учебную фразу. Оба участника должны выбрать один и тот же вариант. Пунктуация, числа, смешанный регистр и символы за пределами ASCII обратимо передаются отдельно. Слоговая разметка для них не строится.

```python
from kl3_lab import ProductiveKL3
from kl3_lab.profile_study import compatible

lang = ProductiveKL3("kryptolang-demo", phonetic="auto")
form = lang.translate("go")
assert form == "resobu"
assert lang.translate_back(form) == "go"
reading = lang.profile.read(form)
assert reading.marked == "re-so-BU"
assert len(compatible(form)) == 4
assert compatible(form, reading.stress) == {"final"}
```

Чтобы сгенерировать дополнительные примеры речи, установи необязательный пакет eSpeak NG. Команда с `--wav` создаёт новый файл, существующий файл останется целым. Команда `python -m kl3_lab.samples` заново создаёт комплект примеров в `talk/`, заменяя файлы записей и `examples.js`.

```powershell
.\.venv\Scripts\python.exe -m pip install espeakng-loader==0.2.4
.\.venv\Scripts\python.exe -m kl3_lab --phonetic heavy --lemma walk --wav walk-heavy.wav
```

Синтезатор читает заданные фонемы. Запись иллюстрирует правила условно. Естественность речи, акцент и разборчивость на слух не оценивались.

## Код и данные

[Правила произношения](../kl3_lab/phonetics.py) · [Нумерация корней](../kl3_lab/syllabic.py) · [Методика измерений](../kl3_lab/profile_study.py) · [Опыты с сообщениями](../kl3_lab/defense.py) · [Пакеты KL2](../kryptolang.py)

[Морфология](../kl3_lab/REPORT.md) · [Новые глаголы](../kl3_lab/PRODUCTIVE.md) · [Длина слова](../kl3_lab/SYLLABIC.md) · [Происхождение словаря](../data/README.md) · [Контрольные формы](../data/kl3_unseen_v1.tsv) · [Рассказ](../kl2-1000-words/original.txt)
