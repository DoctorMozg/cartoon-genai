# **Архитектура автономного локального сервиса генерации комикс-анимации: Комплексное техническое руководство**

## **1\. Введение и архитектурное видение**

Современный ландшафт генеративного искусственного интеллекта переживает фундаментальный сдвиг от облачных SaaS-решений к локальным вычислениям, что обусловлено ростом вычислительной мощности потребительских видеокарт. Для разработчика, обладающего аппаратным обеспечением уровня NVIDIA GeForce RTX 4090 с 24 ГБ видеопамяти (VRAM), открывается возможность создания полностью автономной студии по производству контента, не зависящей от внешних рендер-ферм. Данный отчет представляет собой исчерпывающее техническое руководство по разработке Python-сервиса для автоматической генерации коротких мультфильмов (50-90 секунд) в стилистике «моушн-комикс» (motion comic). Целевыми платформами контента являются TikTok, Instagram Reels и YouTube Shorts, что диктует жесткие требования к формату (вертикальное соотношение сторон 9:16), динамике повествования и визуальной насыщенности.

Ключевая задача проектируемого сервиса — исключить человека из рутинных процессов производства (написание диалогов, рисование кадров, озвучка, монтаж), оставив за ним лишь функцию инициатора запроса. В отличие от веб\-сервисов, которые сталкиваются с проблемами масштабируемости и сетевых задержек, локальная архитектура на базе RTX 4090 позволяет использовать «тяжелые», нескорректированные (unquantized) или минимально квантованные модели, обеспечивая качество, недоступное в стандартных бесплатных тарифах облачных генераторов.

### **1.1 Эволюция подходов к автоматизированной видеогенерации**

Исторически автоматизация видеопроизводства опиралась на шаблонные решения (template-based), где подставлялись лишь текстовые переменные. Современный подход, реализуемый в данном проекте, базируется на генеративном пайплайне (Generative Pipeline). Это означает, что каждый актив — от сценария до пикселей изображения и волновой формы звука — создается с нуля.

Однако, попытка генерировать полноценное видео (text-to-video) с помощью моделей типа Sora или Kling в домашних условиях на текущий момент нецелесообразна по двум причинам: колоссальные требования к вычислительным ресурсам и нестабильность персонажей (flickering). Комикс-стилистика с использованием параллакс-анимации (2.5D) является идеальным техническим компромиссом. Она позволяет зафиксировать визуальный стиль и внешность персонажей в статических изображениях, а динамику добавить за счет алгоритмической обработки глубины сцены.1

### **1.2 Аппаратные ограничения и стратегия управления ресурсами**

Критическим ресурсом в данной архитектуре является видеопамять (VRAM). Карта RTX 4090 обладает 24 ГБ VRAM, что является «золотым стандартом» для энтузиастов, но все же накладывает ограничения при попытке одновременного запуска нескольких нейросетей. Архитектура сервиса должна быть строго последовательной (сериализованной). Мы не можем держать в памяти одновременно модель для генерации изображений (Flux.1), модель для анализа глубины (Depth Anything V2) и модель для синтеза речи (Kokoro).

Сервис должен реализовывать паттерн «Hot-Swap» (горячая замена), при котором Python-оркестратор принудительно выгружает модели из GPU и очищает кэш CUDA (torch.cuda.empty\_cache()) между этапами. Это позволяет использовать самые мощные версии моделей (например, Flux.1 Dev в fp8 или даже bf16), полностью утилизируя потенциал карты для каждой отдельной задачи.3

## ---

**2\. Проектирование сценарного движка (Narrative Engine)**

Любой видеопродукт начинается со сценария. В контексте автоматизации качество сценария определяется не столько художественной ценностью, сколько его структурированностью и машиночитаемостью.

### **2.1 Выбор LLM: Anthropic Claude как стандарт структурированной логики**

Несмотря на требование локальности, генерацию сценария целесообразно оставить на стороне внешнего API по причине вычислительной эффективности. Локальный запуск модели уровня Llama 3 70B, способной писать качественные сценарии, потребует значительного объема VRAM (около 40 ГБ для 4-битной квантовании), что невозможно на одной RTX 4090 без существенного падения производительности всей системы.5

Модели семейства Anthropic Claude (в частности Claude 3.5 Sonnet и ожидаемая Claude 3.7/Opus 4.5) демонстрируют наилучшие показатели в следовании сложным инструкциям и генерации валидного кода/разметки (YAML/JSON).6 Это критически важно, так как ошибка в формате вывода на первом этапе обрушит весь последующий пайплайн. Claude способен строго соблюдать схему YAML, корректно распределять реплики и описывать визуальные сцены языком, понятным для диффузионных моделей.8

### **2.2 Инженерный подход к промптингу (Prompt Engineering) для YAML**

Сервис взаимодействует с API Anthropic, отправляя запрос пользователя, обернутый в системный промпт. Результатом должен быть не текст, а YAML-файл, содержащий полную спецификацию проекта. Использование YAML предпочтительнее JSON в контексте LLM, так как он потребляет меньше токенов (отсутствие скобок и кавычек) и менее склонен к синтаксическим ошибкам при генерации длинных текстов.10

Системный промпт должен содержать жесткие ограничения:

1. **Тайминг:** Суммарная длительность всех сцен должна укладываться в диапазон 50-90 секунд.  
2. **Описание персонажей:** Четкая фиксация визуальных атрибутов (цвет волос, одежда, особенности), которые будут использоваться как константы (trigger words) в промптах для изображений.  
3. **Структура диалогов:** Разделение на спикера, эмоцию и тип бабла (речь, мысль, крик).

Пример структуры ответа, которую ожидает Python-сервис:

| Поле YAML | Тип данных | Назначение |
| :---- | :---- | :---- |
| project\_title | string | Название для создания директории проекта |
| aspect\_ratio | string | Формат (всегда "9:16" для Reels/TikTok) |
| characters | list | Список объектов с полями name, visual\_prompt, voice\_id |
| scenes | list | Последовательность сцен |
| scenes\[i\].visual\_prompt | string | Описание для Flux.1 (без упоминания имен, только внешность) |
| scenes\[i\].camera\_action | string | Тип движения камеры (zoom\_in, pan\_right) |
| scenes\[i\].dialogue | list | Реплики с привязкой к таймингу |

Python-сервис должен использовать библиотеку Pydantic для валидации полученного YAML. Если валидация не проходит (например, отсутствует поле visual\_prompt), сервис автоматически отправляет ошибку обратно в LLM с просьбой исправить структуру — реализуется цикл самокоррекции (Self-Correction Loop).12

## ---

**3\. Визуальный генератор: Интеграция ComfyUI и Flux.1**

Визуальная часть — ядро проекта. Для обеспечения максимальной гибкости и качества мы отказываемся от использования простых библиотек diffusers в пользу **ComfyUI** в режиме API. ComfyUI — это узловая (node-based) система для Stable Diffusion, которая позволяет строить сложные графы обработки изображений и эффективно управляет памятью GPU.13

### **3.1 ComfyUI как "Headless" бэкенд**

Архитектура сервиса предполагает, что ComfyUI запускается локально как сервер (обычно на порту 8188), а Python-скрипт взаимодействует с ним через протокол WebSocket. Это позволяет разработчику визуально настроить граф генерации (workflow) один раз, сохранить его в формате API JSON, и затем программно подменять параметры (промпты, сиды) для каждой новой сцены.

Преимущества такого подхода:

* **Модульность:** Можно легко добавить новые этапы обработки (например, апскейлинг или детализацию лиц), просто обновив JSON-шаблон, не переписывая код Python.  
* **Оптимизация VRAM:** ComfyUI имеет встроенные механизмы выгрузки моделей из памяти, что критично для 24 ГБ VRAM.14

### **3.2 Выбор модели: Flux.1 Dev и квантование**

На момент разработки (конец 2024 \- 2025 год) модель **Flux.1 Dev** является де\-факто стандартом для высококачественной генерации, превосходя SDXL в следовании промптам и качестве текста (что полезно для вывесок и деталей фона, хотя текст в баблах мы будем накладывать отдельно).

Для карты RTX 4090 оптимальным режимом работы является использование квантованной версии модели **Flux.1 Dev FP8** (8-битное число с плавающей точкой). Полная версия (FP16) требует более 22 ГБ VRAM только для весов, что оставляет критически мало места для системы и генерации батчей. Версия FP8 занимает около 12-16 ГБ VRAM, обеспечивая практически идентичное качество при двукратном запасе по памяти.3 Это позволяет параллельно удерживать в памяти энкодеры текста (T5) и модели VAE.

### **3.3 Обеспечение консистентности персонажей (Character Consistency)**

Главная проблема генеративного видео — сохранение узнаваемости персонажей. Если в первой сцене герой носит синюю куртку, а во второй — красную, магия разрушается. Для решения этой задачи используется комбинация техник:

1. Генерация "Character Sheet" (Лист персонажа):  
   Перед началом генерации сцен сервис создает эталонные изображения для каждого персонажа, описанного в YAML. Промпт строится по схеме: ", multiple views, front view, side view, white background, comic book style flat color". Эти изображения сохраняются в папку assets/characters.  
2. Использование IP-Adapter (Image Prompt Adapter):  
   В граф ComfyUI внедряется узел IPAdapter. Для каждой сцены, где присутствует конкретный персонаж, его эталонное изображение подается на вход IP-Adapter. Это заставляет модель Flux генерировать изображение, структурно и визуально соответствующее референсу, игнорируя мелкие вариации. Для комикс-стиля это работает особенно эффективно, так как упрощенная графика прощает мелкие несоответствия.17  
3. LoRA для стилизации:  
   Для получения специфического стиля "западного комикса" или "вебтуна" используется Low-Rank Adaptation (LoRA). Модели вроде ComicStrips-Lora-Fluxdev или Retro Comic Flux загружаются через узел LoraLoader. Python-скрипт управляет весом LoRA (обычно 0.8–1.0), обеспечивая единый визуальный код для всех сцен видео.19

## ---

**4\. Анимационный движок: Эффект "Motion Comic" через 2.5D**

Создание ощущения движения из статического изображения достигается методом параллакса — смещения слоев изображения с разной скоростью в зависимости от их удаленности от камеры.

### **4.1 Оценка глубины: Depth Anything V2**

Для реализации параллакса необходима карта глубины (Depth Map). Модель **Depth Anything V2** (разработанная TikTok/ByteDance) является текущим лидером в монокулярной оценке глубины.21

* **Интеграция:** Модель интегрируется непосредственно в пайплайн через Python-библиотеку transformers или как узел ComfyUI.  
* **Ресурсоемкость:** Модель очень легкая (версия Small или Base) и быстрая, инференс одного кадра на 4090 занимает доли секунды.  
* **Результат:** На выходе получается черно-белое изображение, где яркость пикселя соответствует его близости к камере.

### **4.2 Алгоритм параллакса и виртуальная камера**

Анимация создается путем виртуального перемещения камеры в 3D-пространстве, восстановленном из 2D-изображения и карты глубины.  
Математически процесс описывается следующим образом: для каждого пикселя $(x, y)$ исходного изображения рассчитывается его новое положение $(x', y')$ в момент времени $t$:

$$x'(t) \= x \+ v\_x \\cdot t \\cdot \\frac{1}{D(x,y)}$$

$$y'(t) \= y \+ v\_y \\cdot t \\cdot \\frac{1}{D(x,y)}$$

где $v\_x, v\_y$ — вектор скорости камеры, $D(x,y)$ — значение глубины.  
Для реализации можно использовать библиотеку **Depthflow** внутри ComfyUI 22 или написать собственный скрипт на базе NumPy и cv2.remap. Собственный скрипт предпочтительнее для тонкого контроля над траекторией (например, "наезд" на говорящего персонажа).

* **Проблема окклюзии (Inpainting):** При смещении переднего плана открываются области, которых не было на исходном изображении. Для их заполнения используется простой метод "inpaint" (дорисовка на основе соседних пикселей), так как движения в комикс-анимации обычно медленные и амплитудные, что скрывает артефакты.23

## ---

**5\. Аудио-движок: Локальный синтез речи и SFX**

Звуковое сопровождение критически важно для восприятия. Сервис должен генерировать голоса и звуковые эффекты (SFX) локально, чтобы избежать задержек и затрат.

### **5.1 TTS нового поколения: Kokoro**

Для озвучки персонажей выбрана модель **Kokoro**. Это сверхлегкая (82 млн параметров) модель, которая по качеству и интонационной выразительности конкурирует с проприетарными гигантами вроде ElevenLabs, но работает локально.24

* **Производительность:** На RTX 4090 Kokoro работает со скоростью до 200x от реального времени (то есть 1 минута речи генерируется за 0.3 секунды).  
* **Таймстампы (Alignment):** Критически важная функция. Для корректного отображения "баблов" (пузырей с текстом) необходимо точно знать, когда начинается и заканчивается каждое слово. Используется форк Kokoro или обертка (например, SimplerKokoro или кастомная реализация с ONNX), возвращающая JSON с пословными таймстампами.26

### **5.2 Генерация звуковых эффектов (AudioLDM 2\)**

Для создания атмосферы (звук дождя, шум города, шаги) используется модель **AudioLDM 2**.

* **Принцип работы:** Это диффузионная модель для аудио. Она принимает текстовый промпт (из поля setting в сценарии) и генерирует аудиофайл.29  
* **Оптимизация:** Модель достаточно требовательна к VRAM. В пайплайне она должна запускаться строго *после* завершения работы Flux.1, когда видеопамять очищена.

## ---

**6\. Композитинг: Интеллектуальное наложение "Баблов"**

Самая сложная логическая часть проекта — автоматическое размещение текста. В отличие от субтитров, которые всегда находятся внизу, комикс-баблы должны быть динамичными, указывать на говорящего и не перекрывать важные детали (лица).

### **6.1 Детекция лиц и геометрия сцены**

Перед рендерингом бабла сервис анализирует первый кадр сцены с помощью библиотек компьютерного зрения (Computer Vision).

* **Инструменты:** dlib (68 landmarks) или MediaPipe Face Detection. MediaPipe предпочтительнее за счет скорости и устойчивости к сложным ракурсам.30  
* **Результат:** Сервис получает список ограничивающих рамок (bounding boxes) всех лиц в кадре.

### **6.2 Алгоритм размещения (Bubble Placement Solver)**

Разработанный алгоритм ищет оптимальное место для бабла, решая задачу удовлетворения ограничений (Constraint Satisfaction Problem):

1. **Определение спикера:** Сервис сопоставляет персонажа из сценария с найденными лицами (используя данные из IP-Adapter или позиционные эвристики "слева/справа").  
2. **Сетка кандидатов:** Изображение разбивается на сетку. Клетки, занятые лицами или находящиеся в "мертвых зонах" интерфейса TikTok (нижние 20%, правый край), помечаются как недоступные.  
3. **Поиск региона:** Алгоритм ищет наибольшую свободную прямоугольную область, ближайшую к голове спикера.  
4. **Вектор хвоста:** Вычисляются координаты "рта" спикера и центра бабла. Между ними строится кривая Безье, образующая "хвост" бабла.32

### **6.3 Рендеринг через SVG и CairoSVG**

Для достижения идеального качества линий при любом разрешении, баблы генерируются векторно.

* Python генерирует XML-код формата SVG, описывающий овал (или прямоугольник со скругленными углами) и полигон хвоста.  
* Библиотека **CairoSVG** используется для растеризации SVG в PNG с прозрачным фоном.34  
* Текст внутри бабла форматируется с помощью библиотеки textwrap и рендерится шрифтом в стиле комиксов (например, *Anime Ace* или *Komika*). Важно динамически подбирать размер шрифта, чтобы текст вписывался в найденную область.36

## ---

**7\. Финальная сборка и инфраструктура**

Сборка всех активов в готовый видеофайл производится с помощью **FFmpeg**, управляемого через библиотеку **MoviePy** 2.0.

### **7.1 Сборка таймлайна**

Оркестратор создает объект CompositeVideoClip.

* **Видео-слой:** Последовательность клипов с параллаксом.  
* **Аудио-слой:** Микширование дорожек голоса (привязанных к началу реплик) и фоновой музыки/шумов (looping).  
* **Оверлей-слой:** PNG-изображения баблов накладываются поверх видео. Время их появления синхронизируется с таймстампами начала первой фразы в бабле. Для динамики добавляется анимация появления (pop-in effect) — быстрое масштабирование от 0% до 100% за 0.2 секунды.38

### **7.2 Структура проекта и файловая система**

Организация файлов критична для отладки локального сервиса. Рекомендуемая структура:

/AutoComicService  
├── /models \# Локальные веса (Flux, Kokoro, DepthAnything)  
├── /output  
│ └── /project\_  
│ ├── script.yaml \# Сценарий  
│ ├── /raw\_images \# Результат Flux  
│ ├── /depth\_maps \# Карты глубины  
│ ├── /audio \# WAV файлы голоса  
│ ├── /clips \# Промежуточные MP4  
│ └── final\_video.mp4  
├── /src  
│ ├── narrative.py \# Клиент Anthropic  
│ ├── visuals.py \# Клиент ComfyUI  
│ ├── audio.py \# Инференс Kokoro  
│ ├── layout.py \# Логика баблов (OpenCV/CairoSVG)  
│ └── main.py \# Оркестратор  
└── config.yaml \# Настройки API ключей и путей

### **7.3 Обработка ошибок и восстановление (Resilience)**

Сервис реализует систему чекпоинтов. После каждого этапа (сценарий, генерация фото, аудио) статус записывается в JSON-файл состояния. Если сервис падает (например, OOM или сбой API), при повторном запуске он считывает JSON и продолжает работу с прерванного места, не перегенерируя уже созданные активы. Это экономит время и деньги на API.

## **8\. Заключение**

Предложенная архитектура позволяет одному разработчику с мощной рабочей станцией (RTX 4090\) создать полноценный конвейер по производству контента. Использование локальных моделей (Flux.1 Dev, Kokoro, Depth Anything) минимизирует зависимость от платных сервисов, а интеграция с Anthropic Claude обеспечивает необходимое качество сценариев. Ключом к успеху является жесткое управление ресурсами видеопамяти и использование алгоритмических методов (детектирование лиц, процедурная верстка) для решения задач композиции кадра.

## **Приложение: Таблица использования ресурсов VRAM (RTX 4090\)**

Для эффективного планирования пайплайна приводится расчет потребления видеопамяти на различных этапах.

| Этап пайплайна | Активные модели | Потребление VRAM (приблиз.) | Статус памяти |
| :---- | :---- | :---- | :---- |
| **1\. Сценарий** | Нет (API запрос) | \~0.5 ГБ (ОС \+ дисплей) | Свободно |
| **2\. Визуализация** | Flux.1 Dev (fp8) \+ CLIP \+ VAE \+ LoRA | \~14 \- 18 ГБ | **Высокая нагрузка** |
| **3\. Глубина** | Depth Anything V2 | \~2 \- 4 ГБ | Низкая (после выгрузки Flux) |
| **4\. Аудио** | Kokoro TTS \+ AudioLDM 2 | \~6 \- 8 ГБ | Средняя |
| **5\. Рендер** | FFmpeg (NVENC кодирование) | \~2 \- 4 ГБ | Низкая |

*Примечание: При переходе от этапа 2 к этапу 3 обязателен принудительный вызов сборщика мусора Python и очистка кэша CUDA.*

## **9\. Детальная реализация компонентов**

В данном разделе мы углубимся в технические детали реализации, которые отличают профессиональный инженерный подход от любительских скриптов.

### **9.1 Продвинутая работа с Anthropic API**

Для обеспечения стабильности JSON/YAML вывода, мы используем параметр system в API запросе для задания жесткой ролевой модели.

**Пример структуры промпта (Python):**

Python

SYSTEM\_PROMPT \= """  
You are a professional screenplay writer and technical director for an AI animation studio.  
Your task is to convert a user request into a strictly formatted YAML document.  
Do not output any conversational text. Output ONLY the YAML block.  
The YAML must conform to the following schema:  
\- title: str  
\- mood: str (e.g., "dark noir", "bright cartoon")  
\- characters: list\[dict\] (name, gender, visual\_description, voice\_profile)  
\- scenes: list\[dict\] (id, visual\_prompt, action\_description, characters\_in\_scene, dialogue)

Constraint: The 'visual\_prompt' must be optimized for Flux.1 diffusion model (keyword-based, descriptive).  
Constraint: Total estimated duration must be 60 seconds.  
"""

Использование библиотеки tenacity для реализации паттерна *Exponential Backoff* (экспоненциальная задержка при повторных попытках) позволяет сервису переживать временные сбои API Anthropic без падения.6

### **9.2 Инфраструктура ComfyUI Workflow**

Самый сложный элемент визуальной части — это управление JSON-структурой воркфлоу ComfyUI. Вместо того чтобы хардкодить JSON в Python, рекомендуется создать шаблонный файл workflow\_template.json, в котором динамические поля помечены уникальными маркерами (например, \_\_POSITIVE\_PROMPT\_\_, \_\_SEED\_\_).

**Алгоритм работы с ComfyUI API:**

1. **Загрузка шаблона:** Python считывает JSON.  
2. **Инъекция данных:** Замена маркеров на данные из текущей сцены.  
3. **Генерация Seed:** random.randint(1, 10\*\*14) для уникальности каждой генерации.  
4. **Отправка в очередь:** POST запрос на http://localhost:8188/prompt.  
5. **Мониторинг:** Подключение к WebSocket (ws://localhost:8188/ws) для отслеживания прогресса. ComfyUI отправляет сообщения о статусе выполнения узлов. Скрипт должен ждать сообщения execution\_success.  
6. **Получение результата:** После завершения, сервис забирает имя сгенерированного файла из истории выполнения (/history/{prompt\_id}) и копирует файл из папки output ComfyUI в папку проекта.14

### **9.3 Алгоритм "Умного кадрирования" (Smart Cropping)**

Поскольку Flux.1 обучался на различных соотношениях сторон, он может генерировать 9:16 (1080x1920) напрямую. Однако, для комикс-стиля часто лучше генерировать квадрат (1024x1024) или 4:3, а затем кадрировать, чтобы избежать искажений анатомии, свойственных вертикальным генерациям.  
В пайплайне можно реализовать функцию "Smart Crop": генерируется изображение большего размера, затем с помощью детекции лиц определяется центр композиции, и производится обрезка до 9:16 с сохранением персонажей в кадре.

### **9.4 Синхронизация губ (Lip Sync) — почему мы от нее отказались?**

В исходном запросе упоминалась анимация комикс-стиля. Полноценный Lip Sync (Sadtalker, Wav2Lip) вносит сильные артефакты размытия вокруг рта, что разрушает четкую графику комикса.  
Вместо этого мы используем классический прием аниме/комиксов:

* **Смена стейтов:** Если сцена длинная, можно сгенерировать два изображения: с закрытым ртом и открытым ртом (используя Inpainting или ControlNet с редактированием лица).  
* **Переключение:** В MoviePy мы просто чередуем эти два кадра с частотой 4-6 кадров в секунду во время звучания аудиодорожки. Это выглядит стильно и аутентично для жанра "моушн-комикс", при этом экономя ресурсы GPU по сравнению с нейросетевым липсинком.

### **9.5 Масштабируемость и будущее (Future Proofing)**

Разработанная архитектура является модульной.

* **Замена LLM:** Если выйдет GPT-5 или Llama 4, достаточно заменить класс NarrativeEngine.  
* **Новые модели рендеринга:** Когда выйдет Flux.2 или SD3 станет стабильнее, нужно лишь обновить JSON-шаблон ComfyUI.  
* **Масштабирование:** При необходимости ускорения, можно добавить вторую видеокарту (даже 3090 или 4060 Ti 16GB) и запускать ComfyUI на одном GPU, а LLM/TTS на другом, распараллелив процессы через multiprocessing.

Этот проект демонстрирует, как современный инженерный подход позволяет одному человеку заменить небольшую анимационную студию, используя грамотную оркестрацию нейросетей.

#### **Источники**

1. My Full AI-to-Animation Workflow (Free Project Files), дата последнего обращения: декабря 19, 2025, [https://www.youtube.com/watch?v=rC5V1XtuSI0](https://www.youtube.com/watch?v=rC5V1XtuSI0)  
2. How To Create Viral 3D Animations for YouTube (Full AI Workflow), дата последнего обращения: декабря 19, 2025, [https://www.youtube.com/watch?v=iAqOzDI98lw](https://www.youtube.com/watch?v=iAqOzDI98lw)  
3. VRAM For FLUX 1.0? Just Asking again. : r/StableDiffusion \- Reddit, дата последнего обращения: декабря 19, 2025, [https://www.reddit.com/r/StableDiffusion/comments/1g5hjne/vram\_for\_flux\_10\_just\_asking\_again/](https://www.reddit.com/r/StableDiffusion/comments/1g5hjne/vram_for_flux_10_just_asking_again/)  
4. What GPU is required to run the Qwen/QwQ-32B model from Hugging Face? | AI FAQ, дата последнего обращения: декабря 19, 2025, [https://jarvislabs.ai/ai-faqs/what-gpu-is-required-to-run-qwen-qwq-32b-model-from-hugging-face](https://jarvislabs.ai/ai-faqs/what-gpu-is-required-to-run-qwen-qwq-32b-model-from-hugging-face)  
5. Llama 3.3 (70B) Finetuning \- now with 90K context length and fits on \<41GB VRAM. \- Reddit, дата последнего обращения: декабря 19, 2025, [https://www.reddit.com/r/LocalLLaMA/comments/1hbaioc/llama\_33\_70b\_finetuning\_now\_with\_90k\_context/](https://www.reddit.com/r/LocalLLaMA/comments/1hbaioc/llama_33_70b_finetuning_now_with_90k_context/)  
6. All Claude AI models available in 2025: full list for web, app, API, and cloud platforms, дата последнего обращения: декабря 19, 2025, [https://www.datastudios.org/post/all-claude-ai-models-available-in-2025-full-list-for-web-app-api-and-cloud-platforms](https://www.datastudios.org/post/all-claude-ai-models-available-in-2025-full-list-for-web-app-api-and-cloud-platforms)  
7. Claude (language model) \- Wikipedia, дата последнего обращения: декабря 19, 2025, [https://en.wikipedia.org/wiki/Claude\_(language\_model)](https://en.wikipedia.org/wiki/Claude_\(language_model\))  
8. Claude Sonnet 4.5 \- Anthropic, дата последнего обращения: декабря 19, 2025, [https://www.anthropic.com/claude/sonnet](https://www.anthropic.com/claude/sonnet)  
9. Building Controlled Generative AI Pipelines with FFmpeg \- hoop.dev, дата последнего обращения: декабря 19, 2025, [https://hoop.dev/blog/building-controlled-generative-ai-pipelines-with-ffmpeg/](https://hoop.dev/blog/building-controlled-generative-ai-pipelines-with-ffmpeg/)  
10. Practical Techniques to constraint LLM output in JSON format | by Minyang Chen \- Medium, дата последнего обращения: декабря 19, 2025, [https://mychen76.medium.com/practical-techniques-to-constraint-llm-output-in-json-format-e3e72396c670](https://mychen76.medium.com/practical-techniques-to-constraint-llm-output-in-json-format-e3e72396c670)  
11. How to generate structured data like JSON with LLM models? \- GenAI Stack Exchange, дата последнего обращения: декабря 19, 2025, [https://genai.stackexchange.com/questions/202/how-to-generate-structured-data-like-json-with-llm-models](https://genai.stackexchange.com/questions/202/how-to-generate-structured-data-like-json-with-llm-models)  
12. What's the BEST local LLM for JSON output, while also being smart? \- Reddit, дата последнего обращения: декабря 19, 2025, [https://www.reddit.com/r/LocalLLaMA/comments/1ex6ngu/whats\_the\_best\_local\_llm\_for\_json\_output\_while/](https://www.reddit.com/r/LocalLLaMA/comments/1ex6ngu/whats_the_best_local_llm_for_json_output_while/)  
13. ComfyUI/script\_examples/websockets\_api\_example.py at master \- GitHub, дата последнего обращения: декабря 19, 2025, [https://github.com/comfyanonymous/ComfyUI/blob/master/script\_examples/websockets\_api\_example.py](https://github.com/comfyanonymous/ComfyUI/blob/master/script_examples/websockets_api_example.py)  
14. Hosting a ComfyUI Workflow via API \- 9elements, дата последнего обращения: декабря 19, 2025, [https://9elements.com/blog/hosting-a-comfyui-workflow-via-api/](https://9elements.com/blog/hosting-a-comfyui-workflow-via-api/)  
15. Building a Production-Ready ComfyUI API: A Complete Guide \- ViewComfy, дата последнего обращения: декабря 19, 2025, [https://www.viewcomfy.com/blog/building-a-production-ready-comfyui-api](https://www.viewcomfy.com/blog/building-a-production-ready-comfyui-api)  
16. black-forest-labs/FLUX.1-dev · about flux models \- Hugging Face, дата последнего обращения: декабря 19, 2025, [https://huggingface.co/black-forest-labs/FLUX.1-dev/discussions/277](https://huggingface.co/black-forest-labs/FLUX.1-dev/discussions/277)  
17. In-Depth Guide to Create Consistent Characters with IPAdapter in ComfyUI, дата последнего обращения: декабря 19, 2025, [https://learn.runcomfy.com/create-consistent-characters-with-ipadapter](https://learn.runcomfy.com/create-consistent-characters-with-ipadapter)  
18. Create Consistent Characters in ComfyUI with ControlNet and IPAdapter\! \- YouTube, дата последнего обращения: декабря 19, 2025, [https://www.youtube.com/watch?v=WnIufRnSoxk](https://www.youtube.com/watch?v=WnIufRnSoxk)  
19. zhreyu/ComicStrips-Lora-Fluxdev \- Hugging Face, дата последнего обращения: декабря 19, 2025, [https://huggingface.co/zhreyu/ComicStrips-Lora-Fluxdev](https://huggingface.co/zhreyu/ComicStrips-Lora-Fluxdev)  
20. Retro Comic Flux v2 LoRA : r/StableDiffusion \- Reddit, дата последнего обращения: декабря 19, 2025, [https://www.reddit.com/r/StableDiffusion/comments/1gmwuvz/retro\_comic\_flux\_v2\_lora/](https://www.reddit.com/r/StableDiffusion/comments/1gmwuvz/retro_comic_flux_v2_lora/)  
21. Depth estimation with DepthAnythingV2 and OpenVINO, дата последнего обращения: декабря 19, 2025, [https://docs.openvino.ai/2024/notebooks/depth-anything-v2-with-output.html](https://docs.openvino.ai/2024/notebooks/depth-anything-v2-with-output.html)  
22. akatz-ai/ComfyUI-Depthflow-Nodes \- GitHub, дата последнего обращения: декабря 19, 2025, [https://github.com/akatz-ai/ComfyUI-Depthflow-Nodes](https://github.com/akatz-ai/ComfyUI-Depthflow-Nodes)  
23. Mastering Parallax Maker: Create Stunning 2.5D Animations | Step-by-Step Tutorial, дата последнего обращения: декабря 19, 2025, [https://www.youtube.com/watch?v=Hki9EQyTUP0](https://www.youtube.com/watch?v=Hki9EQyTUP0)  
24. Kokoro \#1 on TTS leaderboard : r/LocalLLaMA \- Reddit, дата последнего обращения: декабря 19, 2025, [https://www.reddit.com/r/LocalLLaMA/comments/1hzuw4z/kokoro\_1\_on\_tts\_leaderboard/](https://www.reddit.com/r/LocalLLaMA/comments/1hzuw4z/kokoro_1_on_tts_leaderboard/)  
25. Kokoro-82M: The best TTS model in just 82 Million parameters | by Mehul Gupta \- Medium, дата последнего обращения: декабря 19, 2025, [https://medium.com/data-science-in-your-pocket/kokoro-82m-the-best-tts-model-in-just-82-million-parameters-512b4ba4f94c](https://medium.com/data-science-in-your-pocket/kokoro-82m-the-best-tts-model-in-just-82-million-parameters-512b4ba4f94c)  
26. WilleIshere/SimplerKokoro: A Python package that makes it easy to use the Kokoro voice synthesis library. \- GitHub, дата последнего обращения: декабря 19, 2025, [https://github.com/WilleIshere/SimplerKokoro](https://github.com/WilleIshere/SimplerKokoro)  
27. Kokoro TTS: Now Generates Subtitles and Word-Level Timestamps \- YouTube, дата последнего обращения: декабря 19, 2025, [https://www.youtube.com/watch?v=e1tdMqKs3n8](https://www.youtube.com/watch?v=e1tdMqKs3n8)  
28. onnx-community/Kokoro-82M-v1.0-ONNX-timestamped \- Hugging Face, дата последнего обращения: декабря 19, 2025, [https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX-timestamped/discussions/2](https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX-timestamped/discussions/2)  
29. AudioLDM 2 \- Hugging Face, дата последнего обращения: декабря 19, 2025, [https://huggingface.co/docs/diffusers/main/api/pipelines/audioldm2](https://huggingface.co/docs/diffusers/main/api/pipelines/audioldm2)  
30. auto-face-align/demos/demo\_1\_alignment/README.md at main \- GitHub, дата последнего обращения: декабря 19, 2025, [https://github.com/SourCherries/auto-face-align/blob/main/demos/demo\_1\_alignment/README.md](https://github.com/SourCherries/auto-face-align/blob/main/demos/demo_1_alignment/README.md)  
31. How to precisely align face in Python with OpenCv and Dlib | by Volodymyr Kovenko, дата последнего обращения: декабря 19, 2025, [https://medium.com/@dsfellow/precise-face-alignment-with-opencv-dlib-e6c8acead262](https://medium.com/@dsfellow/precise-face-alignment-with-opencv-dlib-e6c8acead262)  
32. Dynamically resizing speech bubbles? : r/RenPy \- Reddit, дата последнего обращения: декабря 19, 2025, [https://www.reddit.com/r/RenPy/comments/1gfc3g3/dynamically\_resizing\_speech\_bubbles/](https://www.reddit.com/r/RenPy/comments/1gfc3g3/dynamically_resizing_speech_bubbles/)  
33. Rendering convincing speech bubbles for your game | by Alexander Dzhoganov \- Medium, дата последнего обращения: декабря 19, 2025, [https://medium.com/@alexander.dzhoganov/rendering-convincing-speech-bubbles-for-your-game-6f2821159656](https://medium.com/@alexander.dzhoganov/rendering-convincing-speech-bubbles-for-your-game-6f2821159656)  
34. CairoSVG, дата последнего обращения: декабря 19, 2025, [https://cairosvg.org/](https://cairosvg.org/)  
35. CairoSVG — How to use it in python (especially svg2png) | by ŋıZɑr T \- Medium, дата последнего обращения: декабря 19, 2025, [https://medium.com/@nizarbabut/cairosvg-how-to-use-it-in-python-especially-svg2png-4b73cfb460ff](https://medium.com/@nizarbabut/cairosvg-how-to-use-it-in-python-especially-svg2png-4b73cfb460ff)  
36. PIL how to scale text size in relation to the size of the image \- Stack Overflow, дата последнего обращения: декабря 19, 2025, [https://stackoverflow.com/questions/4902198/pil-how-to-scale-text-size-in-relation-to-the-size-of-the-image](https://stackoverflow.com/questions/4902198/pil-how-to-scale-text-size-in-relation-to-the-size-of-the-image)  
37. Automatically scale text size into bounding box area · Issue \#5669 · python-pillow/Pillow, дата последнего обращения: декабря 19, 2025, [https://github.com/python-pillow/Pillow/issues/5669](https://github.com/python-pillow/Pillow/issues/5669)  
38. MoviePy – Inserting Text in the Video \- GeeksforGeeks, дата последнего обращения: декабря 19, 2025, [https://www.geeksforgeeks.org/python/moviepy-inserting-text-in-the-video/](https://www.geeksforgeeks.org/python/moviepy-inserting-text-in-the-video/)  
39. Add text overlay : r/moviepy \- Reddit, дата последнего обращения: декабря 19, 2025, [https://www.reddit.com/r/moviepy/comments/1hox71k/add\_text\_overlay/](https://www.reddit.com/r/moviepy/comments/1hox71k/add_text_overlay/)