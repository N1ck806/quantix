/* ===== Quantix — settings page =====
 *
 * The page is generated from one schema (SECTIONS). Every control writes a
 * single preference through QuantixPrefs, which applies it to <html> right
 * away; that is why a change here is visible on every other page too.
 *
 * Account panels (profile, contacts, security) stay server-rendered for
 * validation and CSRF; this script only builds their navigation entry.
 */
(function () {
  'use strict';

  var P = window.QuantixPrefs;
  if (!P) return;

  var ui = document.getElementById('st-panels');
  if (!ui) return;

  /* ------------------------------------------------------------------ *
   * Icons
   * ------------------------------------------------------------------ */
  var ICONS = {
    palette: '<path d="M12 3a9 9 0 1 0 0 18c1.4 0 2-.9 2-2 0-1.3-1.2-1.7-1.2-2.8 0-.9.7-1.4 1.7-1.4H16a5 5 0 0 0 5-5C21 6.1 17 3 12 3z"/><circle cx="7.5" cy="10.5" r="1"/><circle cx="10" cy="7" r="1"/><circle cx="14.5" cy="7.5" r="1"/><circle cx="17" cy="11" r="1"/>',
    type: '<path d="M4 6h16M9 6v13M15 6v13"/>',
    layout: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 10h18M9 10v10"/>',
    sliders: '<path d="M5 4v6M5 14v6M12 4v10M12 18v2M19 4v2M19 10v10"/><circle cx="5" cy="12" r="2"/><circle cx="12" cy="16" r="2"/><circle cx="19" cy="8" r="2"/>',
    access: '<circle cx="12" cy="4.5" r="2"/><path d="M4 8h16M12 8v6M12 14l-3 7M12 14l3 7"/>',
    gauge: '<path d="M4 18a8 8 0 1 1 16 0"/><path d="M12 18l4-5"/><circle cx="12" cy="18" r="1.5"/>',
    bell: '<path d="M18 8a6 6 0 1 0-12 0c0 7-3 8-3 8h18s-3-1-3-8"/><path d="M10.5 21a2 2 0 0 0 3 0"/>',
    shield: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M9 12l2 2 4-4"/>',
    terminal: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 9l3 3-3 3M13 15h4"/>',
    user: '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 4-7 8-7s8 3 8 7"/>',
    mail: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/>',
    key: '<circle cx="8" cy="12" r="4"/><path d="M12 12h9M18 12v3M15 12v2"/>',
    globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a15 15 0 0 1 0 18M12 3a15 15 0 0 0 0 18"/>',
    sync: '<path d="M21 12a9 9 0 0 1-15.5 6.2L3 16"/><path d="M3 12a9 9 0 0 1 15.5-6.2L21 8"/><path d="M3 21v-5h5M21 3v5h-5"/>',
    cursor: '<path d="M5 3l14 7-6.5 2L9 19z"/><path d="M12.5 12l2.5 6"/>'
  };

  function icon(name, cls) {
    var path = ICONS[name] || ICONS.sliders;
    return '<svg class="' + (cls || 'st-icon') + '" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + path + '</svg>';
  }

  /* ------------------------------------------------------------------ *
   * Schema
   * ------------------------------------------------------------------ */
  var SECTIONS = [
    {
      id: 'appearance', chapter: 'personalization', icon: 'palette',
      title: 'Внешний вид', eyebrow: 'Персонализация',
      desc: 'Пресет меняет весь фон страницы: градиент, узор, стекло и тени — сразу и на всех страницах.',
      groups: [
        {
          title: 'Готовое оформление',
          desc: 'Один клик задаёт фон, оба акцента, узор, скругления, стекло и тени.',
          rows: [{ type: 'presets' }]
        },
        {
          title: 'Фон страницы',
          desc: 'Что лежит под контентом на каждой странице платформы.',
          rows: [
            { key: 'bgMode', type: 'select', label: 'Режим фона', desc: 'Градиент пресета, картинка страницы, узор или сплошной цвет', options: [['gradient', 'Градиент пресета'], ['artwork', 'Картинка страницы'], ['pattern', 'Узор с градиентом'], ['solid', 'Сплошной цвет']] },
            { key: 'gradientStyle', type: 'select', label: 'Стиль градиента', desc: 'Форма цветного света на фоне', options: [['preset', 'Градиент пресета'], ['aurora', 'Аврора'], ['mesh', 'Цветные пятна'], ['linear', 'Вертикальный'], ['diagonal', 'Диагональ'], ['radial', 'Из центра'], ['horizon', 'Горизонт'], ['flow', 'Поток']] },
            { key: 'bgColor', type: 'color', label: 'Цвет фона', desc: 'База, от которой строятся градиенты и поверхности' },
            { key: 'accentColor', type: 'color', label: 'Основной акцент', desc: 'Кнопки, ссылки и первое пятно градиента' },
            { key: 'accent2Color', type: 'color', label: 'Второй акцент', desc: 'Второе пятно градиента и подсветка' },
            { key: 'bgIntensity', type: 'range', label: 'Сила свечения фона', desc: 'Яркость цветных пятен поверх фона', min: 0, max: 1.5, step: 0.05, unit: '×' },
            { key: 'bgBlur', type: 'range', label: 'Размытие фона', desc: 'Смягчает картинку и градиент под текстом', min: 0, max: 16, step: 1, unit: 'px' },
            { key: 'artworkOpacity', type: 'range', label: 'Прозрачность фона', desc: 'Насколько видна картинка страницы', min: 0, max: 100, step: 1, unit: '%' },
            { key: 'vignette', type: 'range', label: 'Виньетка', desc: 'Затемнение по краям экрана', min: 0, max: 100, step: 1, unit: '%' }
          ]
        },
        {
          title: 'Узор',
          desc: 'Тонкая фактура поверх фона. В режиме «Узор с градиентом» видна всегда.',
          rows: [
            { key: 'texture', type: 'select', label: 'Рисунок узора', desc: 'Линии, точки, волны и другие фактуры', options: [['none', 'Без узора'], ['grid', 'Сетка'], ['graph', 'Миллиметровка'], ['dots', 'Точки'], ['diagonal', 'Диагональ'], ['cross', 'Перекрест'], ['diamonds', 'Ромбы'], ['waves', 'Волны'], ['rings', 'Кольца'], ['checker', 'Шахматка'], ['plus', 'Плюсики'], ['stars', 'Звёзды']] },
            { key: 'patternScale', type: 'range', label: 'Размер узора', desc: 'Масштаб рисунка', min: 0.6, max: 1.8, step: 0.1, unit: '×' },
            { key: 'patternOpacity', type: 'range', label: 'Видимость узора', desc: 'Сила линий поверх фона', min: 0, max: 100, step: 1, unit: '%' }
          ]
        },
        {
          title: 'Тема и поверхности',
          rows: [
            { key: 'themeMode', type: 'select', label: 'Тема', desc: 'Светлая, тёмная или как в системе', options: [['auto', 'Авто'], ['light', 'Светлая'], ['dark', 'Тёмная']] },
            { key: 'headerStyle', type: 'select', label: 'Шапка сайта', desc: 'Стекло, плотная панель или прозрачная полоса', options: [['glass', 'Стекло'], ['frosted', 'Матовое стекло'], ['solid', 'Сплошная'], ['transparent', 'Прозрачная']] },
            { key: 'selectionStyle', type: 'select', label: 'Выделение текста', desc: 'Цвет плашки при выделении мышью', options: [['accent', 'Основной акцент'], ['accent2', 'Второй акцент'], ['soft', 'Мягкое'], ['none', 'Обычное']] },
            { key: 'glassOpacity', type: 'range', label: 'Плотность стекла', desc: 'Непрозрачность панелей и меню', min: 0.4, max: 1, step: 0.02, unit: '%', scale: 100 },
            { key: 'shadowIntensity', type: 'range', label: 'Сила теней', desc: 'Глубина карточек и модалей', min: 0.4, max: 1.6, step: 0.05, unit: '%', scale: 100 },
            { key: 'borderStyle', type: 'select', label: 'Стиль границ', desc: 'Рамки карточек и полей', options: [['solid', 'Сплошные'], ['dashed', 'Пунктир'], ['dotted', 'Точки'], ['none', 'Без границ']] }
          ]
        },
        {
          title: 'Сброс',
          rows: [{ type: 'action', action: 'reset-appearance', label: 'Сбросить оформление', desc: 'Вернуть пресет, фон, узор, цвета и поверхности по умолчанию', button: 'Сбросить' }]
        }
      ]
    },
    {
      id: 'typography', chapter: 'personalization', icon: 'type',
      title: 'Типографика', eyebrow: 'Персонализация',
      desc: 'Гарнитуры и масштаб текста. Шрифт интерфейса действует на каждой странице.',
      groups: [
        {
          title: 'Гарнитуры',
          rows: [
            { key: 'font', type: 'font', label: 'Шрифт интерфейса', desc: 'Основной текст и элементы управления' },
            { key: 'headingFont', type: 'font', label: 'Шрифт заголовков', desc: 'Заголовки всех уровней' },
            { key: 'monoFont', type: 'font', label: 'Моноширинный шрифт', desc: 'Код, формулы и числа', filter: 'mono' }
          ]
        },
        {
          title: 'Текст',
          rows: [
            { key: 'fontSize', type: 'range', label: 'Размер шрифта', desc: 'Базовый размер текста', min: 12, max: 22, step: 1, unit: 'px' },
            { key: 'lineHeight', type: 'select', label: 'Межстрочный интервал', desc: 'Высота строки', options: [['1.2', '1.2 — плотно'], ['1.4', '1.4'], ['1.5', '1.5 — стандарт'], ['1.7', '1.7'], ['2', '2.0 — воздушно']] },
            { key: 'letterSpacing', type: 'range', label: 'Межбуквенное расстояние', desc: 'Трекинг текста', min: -1, max: 3, step: 0.5, unit: 'px' },
            { key: 'fontWeight', type: 'select', label: 'Насыщенность', desc: 'Толщина основного текста', options: [['300', 'Light'], ['400', 'Regular'], ['500', 'Medium'], ['600', 'Semibold'], ['700', 'Bold']] },
            { key: 'codeLigatures', type: 'toggle', label: 'Лигатуры в коде', desc: 'Символьные связки в моноширинном тексте' }
          ]
        }
      ]
    },
    {
      id: 'layout', chapter: 'personalization', icon: 'layout',
      title: 'Макет', eyebrow: 'Персонализация',
      desc: 'Плотность, ширина колонок и отступы. Влияет на все страницы с сеткой.',
      groups: [
        {
          title: 'Сетка',
          rows: [
            { key: 'density', type: 'select', label: 'Плотность интерфейса', desc: 'Размер отступов внутри элементов', options: [['compact', 'Компактная'], ['comfortable', 'Удобная'], ['spacious', 'Просторная']] },
            { key: 'containerWidth', type: 'range', label: 'Ширина контейнера', desc: 'Максимальная ширина контента', min: 960, max: 1600, step: 40, unit: 'px' },
            { key: 'cardGap', type: 'range', label: 'Отступ между карточками', desc: 'Разрыв сеток и панелей', min: 8, max: 32, step: 2, unit: 'px' },
            { key: 'sidebarWidth', type: 'range', label: 'Ширина боковой панели', desc: 'Навигация на страницах с сайдбаром', min: 200, max: 360, step: 10, unit: 'px' }
          ]
        },
        {
          title: 'Навигация',
          rows: [
            { key: 'stickyHeader', type: 'toggle', label: 'Закреплённая шапка', desc: 'Шапка остаётся сверху при прокрутке' },
            { key: 'scrollProgress', type: 'toggle', label: 'Индикатор прокрутки', desc: 'Тонкая полоса прогресса страницы' }
          ]
        }
      ]
    },
    {
      id: 'interface', chapter: 'personalization', icon: 'layout',
      title: 'Интерфейс', eyebrow: 'Персонализация',
      desc: 'Скругления, заголовки, фактура фона и скорость движения — характер интерфейса.',
      groups: [
        {
          title: 'Форма и края',
          rows: [
            { key: 'radiusScale', type: 'range', label: 'Скругление углов', desc: 'Радиус карточек, кнопок и полей', min: 0.4, max: 1.8, step: 0.1, unit: '%', scale: 100 },
            { key: 'headingWeight', type: 'select', label: 'Насыщенность заголовков', desc: 'Толщина всех h1–h6', options: [['500', 'Medium'], ['600', 'Semibold'], ['700', 'Bold'], ['800', 'Extra Bold']] },
            { key: 'uppercaseHeadings', type: 'toggle', label: 'Заголовки капсом', desc: 'Верхний регистр в заголовках' },
            { key: 'navDensity', type: 'select', label: 'Плотность меню', desc: 'Отступы в боковых панелях', options: [['comfortable', 'Удобная'], ['compact', 'Компактная']] }
          ]
        },
        {
          title: 'Атмосфера',
          rows: [
            { key: 'motionSpeed', type: 'range', label: 'Скорость анимаций', desc: 'Множитель длительности переходов', min: 0.5, max: 1.6, step: 0.1, unit: '×' },
            { key: 'scrollbarStyle', type: 'select', label: 'Полосы прокрутки', desc: 'Толщина полос в интерфейсе', options: [['auto', 'Стандартные'], ['thin', 'Тонкие'], ['hidden', 'Скрыть']] }
          ]
        }
      ]
    },
    {
      id: 'buttons', chapter: 'personalization', icon: 'cursor',
      title: 'Кнопки', eyebrow: 'Персонализация',
      desc: 'Вид главных действий на всей платформе: заливка, размер, форма, вес и тень.',
      groups: [
        {
          title: 'Образец',
          desc: 'Живой вид текущих кнопок — меняется вместе с настройками ниже.',
          rows: [{ type: 'preview-buttons' }]
        },
        {
          title: 'Стиль',
          rows: [
            { key: 'buttonStyle', type: 'select', label: 'Заливка главной кнопки', desc: 'Градиент, сплошной цвет, контур и другие варианты', options: [['gradient', 'Градиент'], ['solid', 'Сплошной акцент'], ['outline', 'Контур'], ['glass', 'Стекло'], ['soft', 'Мягкая заливка'], ['ghost', 'Прозрачная']] },
            { key: 'buttonSize', type: 'select', label: 'Размер кнопок', desc: 'Высота и отступы всех кнопок', options: [['compact', 'Компактные'], ['normal', 'Обычные'], ['large', 'Крупные']] },
            { key: 'buttonRadius', type: 'range', label: 'Скругление кнопок', desc: 'От острых углов до круглых таблеток', min: 0.4, max: 1.8, step: 0.1, unit: '%', scale: 100 },
            { key: 'buttonWeight', type: 'select', label: 'Толщина текста', desc: 'Насыщенность подписей на кнопках', options: [['500', 'Medium'], ['600', 'Semibold'], ['700', 'Bold'], ['800', 'Extra Bold']] },
            { key: 'buttonUppercase', type: 'toggle', label: 'Подписи капсом', desc: 'Верхний регистр на главных кнопках' }
          ]
        },
        {
          title: 'Тень',
          rows: [
            { key: 'buttonShadow', type: 'select', label: 'Тень и свечение', desc: 'Как главная кнопка отделяется от фона', options: [['none', 'Без тени'], ['soft', 'Мягкая тень'], ['glow', 'Свечение']] }
          ]
        }
      ]
    },
    {
      id: 'language', chapter: 'personalization', icon: 'globe',
      title: 'Язык', eyebrow: 'Персонализация',
      desc: 'Язык интерфейса сохраняется в аккаунте и включается на всех устройствах.',
      groups: [
        {
          title: 'Интерфейс',
          rows: [
            { key: 'language', type: 'select', label: 'Язык платформы', desc: 'Подписи, меню и подсказки', options: [['', 'Как в браузере'], ['ru', 'Русский'], ['en', 'English'], ['uz', "O'zbekcha"]] }
          ]
        }
      ]
    },
    {
      id: 'behavior', chapter: 'personalization', icon: 'sliders',
      title: 'Поведение', eyebrow: 'Персонализация',
      desc: 'Анимации, звук и интерактивность интерфейса на всей платформе.',
      groups: [
        {
          title: 'Движение и звук',
          rows: [
            { key: 'animations', type: 'toggle', label: 'Анимации', desc: 'Выкл — интерфейс полностью статичный: без переходов, движения фона и летающих карточек' },
            { key: 'animatedWallpaper', type: 'toggle', label: 'Анимированные обои', desc: 'Живой фон под страницами. Выкл — спокойный фон без движения' },
            { key: 'wallpaperStyle', type: 'select', label: 'Стиль обоев', desc: 'Что движется под контентом', options: [['aurora', 'Аврора'], ['hexgrid', 'Соты'], ['dots', 'Точки'], ['waves', 'Волны']] },
            { key: 'wallpaperOpacity', type: 'range', label: 'Сила обоев', desc: 'Насколько заметен живой фон', min: 0, max: 100, step: 1, unit: '%' },
            { key: 'wallpaperSpeed', type: 'range', label: 'Скорость обоев', desc: 'Медленнее — спокойнее, быстрее — бодрее', min: 0.25, max: 2.5, step: 0.25, unit: '×' },
            { key: 'sound', type: 'toggle', label: 'Звук интерфейса', desc: 'Клик по кнопкам и переключателям на всех страницах' },
            { key: 'soundType', type: 'select', label: 'Тип звука', desc: 'Тембр клика', options: [['click', 'Клик'], ['pop', 'Поп'], ['beep', 'Бип'], ['chime', 'Колокольчик'], ['soft', 'Мягкий']] },
            { key: 'soundVolume', type: 'range', label: 'Громкость звука', desc: 'Уровень клика', min: 0, max: 100, step: 1, unit: '%' },
            { type: 'action', action: 'test-sound', label: 'Проверка звука', desc: 'Проиграть выбранный звук', button: 'Проиграть', noSound: true }
          ]
        },
        {
          title: 'Взаимодействие',
          rows: [
            { key: 'pageTransitions', type: 'toggle', label: 'Переходы страниц', desc: 'Заставка между страницами' },
            { key: 'smoothScroll', type: 'toggle', label: 'Плавная прокрутка', desc: 'Мягкий скролл во всём интерфейсе' },
            { key: 'hoverEffects', type: 'toggle', label: 'Эффекты наведения', desc: 'Подъём карточек и подсветка' },
            { key: 'tooltips', type: 'toggle', label: 'Подсказки', desc: 'Всплывающие пояснения' },
            { key: 'confirmDialogs', type: 'toggle', label: 'Диалоги подтверждения', desc: 'Спрашивать перед сбросом настроек' },
            { key: 'keyboardShortcuts', type: 'toggle', label: 'Горячие клавиши', desc: 'Ctrl+K, «/» и другие' },
            { key: 'autoSave', type: 'toggle', label: 'Автосохранение', desc: 'Изменения применяются без кнопки «Сохранить»' }
          ]
        }
      ]
    },
    {
      id: 'accessibility', chapter: 'personalization', icon: 'access',
      title: 'Доступность', eyebrow: 'Персонализация',
      desc: 'Контраст, движение и размеры целей — для комфортной работы.',
      groups: [
        {
          title: 'Восприятие',
          rows: [
            { key: 'reducedMotion', type: 'toggle', label: 'Уменьшить движение', desc: 'Отключить анимации и переходы' },
            { key: 'highContrast', type: 'toggle', label: 'Высокая контрастность', desc: 'Усиленные границы и разделители' },
            { key: 'focusRing', type: 'toggle', label: 'Кольцо фокуса', desc: 'Заметная рамка у активного элемента' },
            { key: 'colorBlind', type: 'select', label: 'Коррекция цветов', desc: 'Фильтр для цветовой слепоты', options: [['none', 'Нет'], ['protanopia', 'Протанопия'], ['deuteranopia', 'Дейтеранопия'], ['tritanopia', 'Тританопия']] }
          ]
        },
        {
          title: 'Читаемость',
          rows: [
            { key: 'largeTargets', type: 'toggle', label: 'Крупные элементы', desc: 'Увеличенные кнопки и ссылки' },
            { key: 'underlineLinks', type: 'toggle', label: 'Подчёркивать ссылки', desc: 'Ссылки всегда с подчёркиванием' }
          ]
        }
      ]
    },
    {
      id: 'performance', chapter: 'personalization', icon: 'gauge',
      title: 'Производительность', eyebrow: 'Персонализация',
      desc: 'Скорость загрузки и нагрузка на устройство.',
      groups: [
        {
          title: 'Загрузка',
          rows: [
            { key: 'lazyLoad', type: 'toggle', label: 'Ленивая загрузка', desc: 'Изображения грузятся по мере прокрутки' },
            { key: 'prefetch', type: 'toggle', label: 'Предзагрузка страниц', desc: 'Соседние страницы готовятся заранее' },
            { key: 'reduceEffects', type: 'toggle', label: 'Меньше эффектов', desc: 'Убрать фоновые анимации и сетку' },
            { key: 'animationFps', type: 'select', label: 'Частота анимаций', desc: '30 FPS останавливает фоновую анимацию', options: [['30', '30 FPS — экономно'], ['60', '60 FPS — плавно']] }
          ]
        }
      ]
    },
    {
      id: 'notifications', chapter: 'personalization', icon: 'bell',
      title: 'Уведомления', eyebrow: 'Персонализация',
      desc: 'Как платформа сообщает о событиях.',
      groups: [
        {
          title: 'Каналы',
          rows: [
            { key: 'desktopNotifications', type: 'toggle', label: 'Уведомления браузера', desc: 'Системные уведомления на рабочем столе' },
            { key: 'soundNotifications', type: 'toggle', label: 'Звук уведомлений', desc: 'Сигнал при новом событии' },
            { key: 'notificationDuration', type: 'select', label: 'Длительность показа', desc: 'Сколько висит уведомление', options: [['2000', '2 секунды'], ['4000', '4 секунды'], ['6000', '6 секунд'], ['10000', '10 секунд']] }
          ]
        }
      ]
    },
    {
      id: 'privacy', chapter: 'personalization', icon: 'shield',
      title: 'Конфиденциальность', eyebrow: 'Персонализация',
      desc: 'Что платформа может собирать и хранить.',
      groups: [
        {
          title: 'Данные',
          rows: [
            { key: 'analytics', type: 'toggle', label: 'Аналитика', desc: 'Анонимная статистика использования' },
            { key: 'crashReports', type: 'toggle', label: 'Отчёты об ошибках', desc: 'Помогают быстрее находить сбои' },
            { key: 'personalizedAds', type: 'toggle', label: 'Персонализация', desc: 'Учитывать предпочтения в рекомендациях' }
          ]
        }
      ]
    },
    {
      id: 'advanced', chapter: 'personalization', icon: 'terminal',
      title: 'Расширенные', eyebrow: 'Персонализация',
      desc: 'Отладка, эксперименты и полный сброс.',
      groups: [
        {
          title: 'Для разработки',
          rows: [
            { key: 'debugMode', type: 'toggle', label: 'Режим отладки', desc: 'Метка DEBUG и служебная информация' },
            { key: 'experimental', type: 'toggle', label: 'Экспериментальные функции', desc: 'Бета-возможности платформы' }
          ]
        },
        {
          title: 'Сброс',
          rows: [{ type: 'action', action: 'reset-all', label: 'Сбросить все настройки', desc: 'Вернуть каждый параметр к значению по умолчанию', button: 'Сбросить всё' }]
        }
      ]
    }
  ];

  var SECTION_BY_ID = {};
  SECTIONS.forEach(function (section) { SECTION_BY_ID[section.id] = section; });

  var PRESET_META = {
    graphite: ['Графит', 'Угольный градиент, циан и янтарь'],
    slate: ['Сталь', 'Холодный синий градиент для долгого чтения'],
    ink: ['Тушь', 'Почти чёрный градиент, монохром без рамок'],
    umber: ['Умбра', 'Тёплый градиент и печатный янтарь'],
    neon: ['Неон', 'Фиолетовый и циан на почти чёрном'],
    forest: ['Лес', 'Глубокий зелёный градиент с кольцами'],
    ocean: ['Океан', 'Синий градиент с волнами'],
    sunset: ['Закат', 'Тёплый оранжевый горизонт'],
    rose: ['Роза', 'Розовый градиент с точками'],
    mono: ['Моно', 'Серый градиент без цвета'],
    cyber: ['Кибер', 'Терминальный градиент с сеткой'],
    gold: ['Золото', 'Янтарный градиент с ромбами']
  };

  var THEME_LABEL = { auto: 'Авто', light: 'Светлая', dark: 'Тёмная' };
  var DENSITY_LABEL = { compact: 'Компактная', comfortable: 'Удобная', spacious: 'Просторная' };
  var BG_MODE_LABEL = { gradient: 'Градиент', artwork: 'Картинка', pattern: 'Узор', solid: 'Сплошной' };
  var BTN_STYLE_LABEL = { gradient: 'Градиент', solid: 'Сплошной', outline: 'Контур', glass: 'Стекло', soft: 'Мягкая', ghost: 'Прозрачная' };

  function presetName(key) { return (PRESET_META[key] || PRESET_META.graphite)[0]; }

  function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, function (ch) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch];
    });
  }

  function make(html) {
    var template = document.createElement('template');
    template.innerHTML = html.trim();
    return template.content.firstElementChild;
  }

  /* ------------------------------------------------------------------ *
   * Toast
   * ------------------------------------------------------------------ */
  var toastEl = document.getElementById('st-toast');
  var toastTimer = null;
  function toast(text) {
    if (window.QuantixToast) { window.QuantixToast.show(text, 'success', { noTitle: true }); return; }
    if (!toastEl) return;
    toastEl.innerHTML = '<span class="st-toast__icon" aria-hidden="true">✓</span><span>' + escapeHtml(text) + '</span>';
    toastEl.classList.add('is-visible');
    window.clearTimeout(toastTimer);
    var duration = parseInt(P.get('notificationDuration'), 10) || 4000;
    toastTimer = window.setTimeout(function () { toastEl.classList.remove('is-visible'); }, duration);
  }

  function changed(message) { toast(message || 'Сохранено'); }

  function rangeLabel(def, value) {
    var number = parseFloat(value);
    if (isNaN(number)) number = 0;
    var shown = def.scale && def.scale !== 1 ? Math.round(number * def.scale) : Math.round(number * 10) / 10;
    return shown + (def.unit || '');
  }

  /* ------------------------------------------------------------------ *
   * Rows
   * ------------------------------------------------------------------ */
  function rowShell(def) {
    var row = make(
      '<div class="st-row" data-row="' + escapeHtml(def.key || def.type) + '">' +
        '<div class="st-row__text">' +
          '<span class="st-row__label">' + escapeHtml(def.label) + '</span>' +
          (def.desc ? '<span class="st-row__desc">' + escapeHtml(def.desc) + '</span>' : '') +
        '</div>' +
        '<div class="st-row__control"></div>' +
      '</div>'
    );
    row.dataset.search = [def.label, def.desc, def.key].filter(Boolean).join(' ').toLowerCase();
    return row;
  }

  function buildToggle(def) {
    var row = rowShell(def);
    var control = row.querySelector('.st-row__control');
    control.innerHTML =
      '<label class="st-toggle">' +
        '<input type="checkbox" id="qx-' + def.key + '"' + (P.get(def.key) === '1' ? ' checked' : '') + '>' +
        '<span class="st-toggle__track"><span class="st-toggle__knob"></span></span>' +
      '</label>';
    control.querySelector('input').addEventListener('change', function (event) {
      P.set(def.key, event.target.checked ? '1' : '0');
      changed();
    });
    return row;
  }

  function initSelect(selectRoot, onChange) {
    var trigger = selectRoot.querySelector('.q-select__trigger');
    var menu = selectRoot.querySelector('.q-select__menu');
    var options = Array.prototype.slice.call(menu.querySelectorAll('.q-select__option'));
    var isOpen = false;

    // Panels, groups and scroll boxes all clip their own children, so the list
    // is moved to <body> and positioned against the trigger. That keeps it
    // above every other element on the page.
    menu.classList.add('q-select__menu--portal');
    document.body.appendChild(menu);

    function position() {
      var rect = trigger.getBoundingClientRect();
      var width = Math.min(Math.max(rect.width, 190), window.innerWidth - 16);
      var height = Math.min(menu.scrollHeight || 260, 300);
      var gap = 7;
      var left = Math.min(Math.max(8, rect.left), window.innerWidth - width - 8);
      var below = rect.bottom + gap;
      var above = rect.top - height - gap;
      var top = below;
      var origin = 'top center';
      if (below + height > window.innerHeight - 10 && above > 10) {
        top = above;
        origin = 'bottom center';
      }
      menu.style.left = Math.round(left) + 'px';
      menu.style.top = Math.round(Math.max(10, top)) + 'px';
      menu.style.width = Math.round(width) + 'px';
      menu.style.minWidth = Math.round(width) + 'px';
      menu.style.transformOrigin = origin;
    }

    function setOpen(open) {
      isOpen = open;
      selectRoot.classList.toggle('is-open', open);
      menu.classList.toggle('is-open', open);
      trigger.setAttribute('aria-expanded', open ? 'true' : 'false');
      if (open) {
        position();
        menu.scrollTop = 0;
      }
    }

    function choose(value) {
      selectRoot.dataset.value = value;
      var active = options.filter(function (btn) { return btn.dataset.value === value; })[0];
      options.forEach(function (btn) {
        var on = btn === active;
        btn.classList.toggle('is-active', on);
        btn.setAttribute('aria-selected', on ? 'true' : 'false');
      });
      var label = active ? active.querySelector('.q-select__option-label').textContent : value;
      selectRoot.querySelector('.q-select__value').textContent = label;
      setOpen(false);
      trigger.focus();
      if (onChange) onChange(value);
    }

    trigger.addEventListener('click', function (event) {
      event.stopPropagation();
      setOpen(!isOpen);
    });
    trigger.addEventListener('keydown', function (event) {
      if (event.key === 'ArrowDown' || event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        setOpen(true);
        var active = menu.querySelector('.q-select__option.is-active') || options[0];
        if (active) active.focus();
      }
    });
    options.forEach(function (btn) {
      btn.addEventListener('click', function (event) {
        event.stopPropagation();
        choose(btn.dataset.value);
      });
      btn.addEventListener('keydown', function (event) {
        if (event.key === 'Enter' || event.key === ' ') {
          event.preventDefault();
          choose(btn.dataset.value);
        } else if (event.key === 'Escape') {
          setOpen(false);
          trigger.focus();
        } else if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
          event.preventDefault();
          var index = options.indexOf(btn);
          var next = options[event.key === 'ArrowDown' ? index + 1 : index - 1];
          if (next) next.focus();
        }
      });
    });

    // Keep the floating list attached to its trigger while scrolling/resizing.
    window.addEventListener('resize', function () { if (isOpen) position(); });
    window.addEventListener('scroll', function () { if (isOpen) position(); }, true);

    document.addEventListener('click', function (event) {
      if (!selectRoot.contains(event.target) && !menu.contains(event.target)) setOpen(false);
    });
    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape') setOpen(false);
    });

    selectRoot.setValue = function (value) {
      var active = options.filter(function (btn) { return btn.dataset.value === value; })[0];
      if (!active) return;
      options.forEach(function (btn) {
        var on = btn === active;
        btn.classList.toggle('is-active', on);
        btn.setAttribute('aria-selected', on ? 'true' : 'false');
      });
      selectRoot.dataset.value = value;
      selectRoot.querySelector('.q-select__value').textContent = active.querySelector('.q-select__option-label').textContent;
    };
  }

  function buildSelect(def) {
    var row = rowShell(def);
    var control = row.querySelector('.st-row__control');
    var current = P.get(def.key);
    var found = def.options.filter(function (pair) { return pair[0] === current; })[0] || def.options[0];

    var selectRoot = make(
      '<div class="q-select" id="qx-' + def.key + '" data-value="' + escapeHtml(current) + '">' +
        '<button type="button" class="q-select__trigger" aria-haspopup="listbox" aria-expanded="false">' +
          '<span class="q-select__value">' + escapeHtml(found[1]) + '</span>' +
          '<svg class="q-select__chev" viewBox="0 0 12 12" width="10" height="10" aria-hidden="true"><path d="M2 4l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>' +
        '</button>' +
        '<div class="q-select__menu" role="listbox">' +
          def.options.map(function (pair) {
            return '<button type="button" class="q-select__option' + (pair[0] === current ? ' is-active' : '') + '" role="option" aria-selected="' + (pair[0] === current) + '" data-value="' + escapeHtml(pair[0]) + '">' +
              '<span class="q-select__option-label">' + escapeHtml(pair[1]) + '</span>' +
              '<span class="q-select__option-check" aria-hidden="true">✓</span>' +
            '</button>';
          }).join('') +
        '</div>' +
      '</div>'
    );
    control.appendChild(selectRoot);
    initSelect(selectRoot, function (value) {
      P.set(def.key, value);
      changed();
    });
    return row;
  }

  function buildRange(def) {
    var row = rowShell(def);
    var control = row.querySelector('.st-row__control');
    var value = P.get(def.key);
    control.innerHTML =
      '<div class="st-range">' +
        '<input type="range" id="qx-' + def.key + '" min="' + def.min + '" max="' + def.max + '" step="' + (def.step || 1) + '" value="' + escapeHtml(value) + '" aria-label="' + escapeHtml(def.label) + '">' +
        '<output class="st-range__value" for="qx-' + def.key + '">' + escapeHtml(rangeLabel(def, value)) + '</output>' +
      '</div>';
    var input = control.querySelector('input');
    var output = control.querySelector('output');
    input.style.setProperty('--fill', ((parseFloat(value) - def.min) / (def.max - def.min) * 100) + '%');
    input.addEventListener('input', function () {
      output.textContent = rangeLabel(def, input.value);
      input.style.setProperty('--fill', ((parseFloat(input.value) - def.min) / (def.max - def.min) * 100) + '%');
      P.set(def.key, input.value);
    });
    input.addEventListener('change', function () { changed(); });
    return row;
  }

  function buildColor(def) {
    var row = rowShell(def);
    var control = row.querySelector('.st-row__control');
    var value = P.get(def.key);
    control.innerHTML =
      '<label class="st-color">' +
        '<span class="st-color__swatch" style="--swatch:' + escapeHtml(value) + '">' +
          '<input type="color" id="qx-' + def.key + '" value="' + escapeHtml(value) + '" aria-label="' + escapeHtml(def.label) + '">' +
        '</span>' +
        '<code class="st-color__hex">' + escapeHtml(String(value).toUpperCase()) + '</code>' +
      '</label>';
    var input = control.querySelector('input');
    var hex = control.querySelector('.st-color__hex');
    var swatch = control.querySelector('.st-color__swatch');
    input.addEventListener('input', function () {
      hex.textContent = input.value.toUpperCase();
      swatch.style.setProperty('--swatch', input.value);
      P.set(def.key, input.value);
    });
    input.addEventListener('change', function () { changed(); });
    return row;
  }

  function buildFont(def) {
    var row = rowShell(def);
    var control = row.querySelector('.st-row__control');
    var options = P.FONT_OPTIONS.filter(function (option) {
      if (def.filter === 'mono') return option.kind === 'mono';
      return option.kind !== 'mono';
    });
    var currentKey = P.fontKeyFromValue(P.get(def.key));
    var current = options.filter(function (option) { return option.key === currentKey; })[0] || options[0];

    function fontFace(option) {
      return 'font-family:' + option.stack.replace(/"/g, '&quot;');
    }

    var selectRoot = make(
      '<div class="q-select q-select--font" id="qx-' + def.key + '" data-value="' + escapeHtml(current.key) + '">' +
        '<button type="button" class="q-select__trigger" aria-haspopup="listbox" aria-expanded="false">' +
          '<span class="q-select__preview q-select__preview--' + current.kind + '" style="' + fontFace(current) + '">Aa</span>' +
          '<span class="q-select__value">' + escapeHtml(current.label) + '</span>' +
          '<svg class="q-select__chev" viewBox="0 0 12 12" width="10" height="10" aria-hidden="true"><path d="M2 4l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>' +
        '</button>' +
        '<div class="q-select__menu" role="listbox">' +
          options.map(function (option) {
            return '<button type="button" class="q-select__option' + (option.key === current.key ? ' is-active' : '') + '" role="option" data-value="' + option.key + '" aria-selected="' + (option.key === current.key) + '">' +
              '<span class="q-select__option-preview q-select__preview--' + option.kind + '" style="' + fontFace(option) + '">Aa</span>' +
              '<span class="q-select__option-label">' + escapeHtml(option.label) + '</span>' +
              '<span class="q-select__option-check" aria-hidden="true">✓</span>' +
            '</button>';
          }).join('') +
        '</div>' +
      '</div>'
    );
    control.appendChild(selectRoot);
    initSelect(selectRoot, function (key) {
      P.set(def.key, key);
      var chosen = options.filter(function (option) { return option.key === key; })[0];
      var preview = selectRoot.querySelector('.q-select__trigger .q-select__preview');
      if (chosen && preview) {
        preview.className = 'q-select__preview q-select__preview--' + chosen.kind;
        preview.style.fontFamily = chosen.stack;
      }
      changed();
    });
    return row;
  }

  function buildPresets() {
    var row = make('<div class="st-row st-row--presets"><div class="st-presets" role="radiogroup" aria-label="Пресеты оформления"></div></div>');
    var grid = row.querySelector('.st-presets');
    grid.innerHTML = P.PRESETS.map(function (key) {
      var colors = P.PRESET_COLORS[key] || P.PRESET_COLORS.graphite;
      var meta = PRESET_META[key] || [key, ''];
      var preview = 'radial-gradient(circle at 24% 20%, ' + colors.accent + 'cc, transparent 62%),' +
        'radial-gradient(circle at 82% 78%, ' + colors.accent2 + 'aa, transparent 60%),' + colors.bg;
      return '<button type="button" class="qx-preset" role="radio" aria-checked="false" data-preset="' + key + '">' +
        '<span class="qx-preset__preview" aria-hidden="true" style="background:' + preview + '"><span class="qx-preset__card"></span></span>' +
        '<span class="qx-preset__meta">' +
          '<span class="qx-preset__name">' + escapeHtml(meta[0]) + '</span>' +
          '<span class="qx-preset__note">' + escapeHtml(meta[1]) + '</span>' +
        '</span>' +
        '<span class="qx-preset__check" aria-hidden="true">✓</span>' +
      '</button>';
    }).join('');

    grid.addEventListener('click', function (event) {
      var button = event.target.closest('.qx-preset');
      if (!button) return;
      var key = button.dataset.preset;
      var colors = P.PRESET_COLORS[key];
      if (!colors) return;
      P.setMany({
        preset: key,
        bgColor: colors.bg,
        accentColor: colors.accent,
        accent2Color: colors.accent2,
        bgMode: 'gradient',
        gradientStyle: 'preset',
        glassOpacity: colors.glass,
        shadowIntensity: colors.shadow,
        radiusScale: colors.radius,
        texture: colors.texture
      });
      changed('Оформление «' + presetName(key) + '» применено');
    });
    return row;
  }

  function buildButtonPreview() {
    var row = make(
      '<div class="st-row" data-row="button-preview">' +
        '<div class="st-row__text">' +
          '<span class="st-row__label">Образец</span>' +
          '<span class="st-row__desc">Так выглядят кнопки при текущих настройках</span>' +
        '</div>' +
        '<div class="st-row__control"><div class="st-btn-preview">' +
          '<button type="button" class="btn btn-primary">Главная</button>' +
          '<button type="button" class="btn">Обычная</button>' +
          '<button type="button" class="btn btn-ghost">Лёгкая</button>' +
        '</div></div>' +
      '</div>'
    );
    row.dataset.search = 'образец кнопки кнопка preview';
    return row;
  }

  function buildAction(def) {
    var row = rowShell(def);
    var control = row.querySelector('.st-row__control');
    control.innerHTML = '<button type="button" class="st-btn st-btn--ghost" data-action="' + def.action + '"' +
      (def.noSound ? ' data-no-sound' : '') + '>' + escapeHtml(def.button || 'Выполнить') + '</button>';
    return row;
  }

  function buildRow(def) {
    switch (def.type) {
      case 'toggle': return buildToggle(def);
      case 'select': return buildSelect(def);
      case 'range': return buildRange(def);
      case 'color': return buildColor(def);
      case 'font': return buildFont(def);
      case 'presets': return buildPresets();
      case 'preview-buttons': return buildButtonPreview();
      case 'action': return buildAction(def);
      default: return rowShell(def);
    }
  }

  /* ------------------------------------------------------------------ *
   * Panels
   * ------------------------------------------------------------------ */
  function buildPanel(section) {
    var panel = make(
      '<section class="st-panel" id="' + section.id + '" data-panel="' + section.id + '" data-chapter="' + section.chapter + '" data-title="' + escapeHtml(section.title) + '" data-icon="' + section.icon + '" hidden>' +
        '<header class="st-panel__head">' +
          '<span class="st-panel__icon">' + icon(section.icon) + '</span>' +
          '<div class="st-panel__titles">' +
            '<span class="st-eyebrow">' + escapeHtml(section.eyebrow) + '</span>' +
            '<h2>' + escapeHtml(section.title) + '</h2>' +
            '<p>' + escapeHtml(section.desc) + '</p>' +
          '</div>' +
          '<button type="button" class="st-btn st-btn--quiet st-panel__reset" data-reset-section="' + section.id + '">Сбросить раздел</button>' +
        '</header>' +
        '<div class="st-panel__body"></div>' +
      '</section>'
    );
    var body = panel.querySelector('.st-panel__body');
    section.groups.forEach(function (group) {
      var groupEl = make(
        '<div class="st-group">' +
          '<div class="st-group__head">' +
            '<h3 class="st-group__title">' + escapeHtml(group.title) + '</h3>' +
            (group.desc ? '<p class="st-group__desc">' + escapeHtml(group.desc) + '</p>' : '') +
          '</div>' +
          '<div class="st-group__rows"></div>' +
        '</div>'
      );
      var rows = groupEl.querySelector('.st-group__rows');
      group.rows.forEach(function (def) { rows.appendChild(buildRow(def)); });
      body.appendChild(groupEl);
    });
    return panel;
  }

  SECTIONS.forEach(function (section) { ui.appendChild(buildPanel(section)); });

  var emptyState = make(
    '<div class="st-empty" id="st-empty" hidden>' +
      '<span class="st-empty__icon" aria-hidden="true">⌕</span>' +
      '<p class="st-empty__title">Ничего не найдено</p>' +
      '<p class="st-empty__text">Попробуйте другое слово — например «шрифт», «тень» или «звук».</p>' +
    '</div>'
  );
  ui.appendChild(emptyState);

  /* ------------------------------------------------------------------ *
   * Account sync panel (only for a signed-in account)
   * ------------------------------------------------------------------ */
  var syncPanelEl = null;

  function buildSyncPanel() {
    var panel = make(
      '<section class="st-panel st-panel--account" id="account-sync" data-panel="account-sync" data-chapter="account" data-title="Синхронизация" data-icon="sync" hidden>' +
        '<div class="tool-bar">' +
          '<h2>Синхронизация</h2>' +
          '<span class="st-sync-pill" data-sync-pill>Готово</span>' +
        '</div>' +
        '<div class="account-panel st-sync-panel">' +
          '<div class="account-panel__head">' +
            '<div>' +
              '<h3>Настройки в аккаунте</h3>' +
              '<p>Оформление, шрифты, язык и поведение хранятся в аккаунте. Войдите с другого устройства — и увидите то же самое.</p>' +
            '</div>' +
          '</div>' +
          '<div class="st-sync-actions">' +
            '<button type="button" class="st-btn st-btn--primary" data-sync-push>Сохранить в аккаунт</button>' +
            '<button type="button" class="st-btn st-btn--ghost" data-sync-reload>Загрузить из аккаунта</button>' +
          '</div>' +
          '<p class="st-sync-note">Загрузка заменит оформление на этом устройстве сохранённым в аккаунте. Ревизия: <code data-sync-rev>—</code></p>' +
        '</div>' +
      '</section>'
    );
    panel.querySelector('[data-sync-push]').addEventListener('click', function () {
      // Bound network save: repeated clicks within a short window do not
      // fire many requests — one save is debounced and the rest are ignored.
      saveTimer({ preview: P.all(), immediate: false });
      toast('Сохраняем настройки в аккаунте');
    });
    panel.querySelector('[data-sync-reload]').addEventListener('click', async function () {
      if (!(await confirmAction('Заменить оформление на этом устройстве настройками из аккаунта?'))) return;
      P.sync.reload().then(function () {
        syncControls();
        toast('Настройки загружены из аккаунта');
      }).catch(function () {
        toast('Не удалось загрузить настройки');
      });
    });
    ui.appendChild(panel);
    syncPanelEl = panel;
    return panel;
  }

  if (P.sync && P.sync.available()) buildSyncPanel();

  var accountPanels = Array.prototype.slice.call(document.querySelectorAll('[data-panel][data-chapter="account"]'));

  /* ------------------------------------------------------------------ *
   * Navigation
   * ------------------------------------------------------------------ */
  var navHost = document.getElementById('st-nav-chapters');

  function buildNav() {
    if (!navHost) return;
    var chapters = [
      { id: 'personalization', title: 'Персонализация', icon: 'sliders', panelIds: SECTIONS.map(function (s) { return s.id; }) },
      { id: 'account', title: 'Аккаунт', icon: 'user', panelIds: accountPanels.map(function (panel) { return panel.dataset.panel; }) }
    ];
    navHost.innerHTML = chapters.filter(function (chapter) { return chapter.panelIds.length; }).map(function (chapter) {
      var links = chapter.panelIds.map(function (id) {
        var def = SECTION_BY_ID[id];
        var panel = document.getElementById(id);
        var title = def ? def.title : (panel && panel.dataset.title) || id;
        var iconName = def ? def.icon : (panel && panel.dataset.icon) || 'user';
        return '<li><a href="#' + id + '" class="st-nav__link" data-section="' + id + '">' +
          '<span class="st-nav__icon">' + icon(iconName) + '</span>' +
          '<span class="st-nav__label">' + escapeHtml(title) + '</span>' +
        '</a></li>';
      }).join('');
      return '<div class="st-nav__chapter" data-chapter="' + chapter.id + '">' +
        '<button type="button" class="st-nav__chapter-btn" aria-expanded="true">' +
          '<span class="st-nav__chapter-icon">' + icon(chapter.icon) + '</span>' +
          '<span>' + chapter.title + '</span>' +
          '<span class="st-nav__chevron" aria-hidden="true"></span>' +
        '</button>' +
        '<ul class="st-nav__list">' + links + '</ul>' +
      '</div>';
    }).join('');

    navHost.querySelectorAll('.st-nav__chapter-btn').forEach(function (button) {
      button.addEventListener('click', function () {
        var chapter = button.closest('.st-nav__chapter');
        var collapsed = chapter.classList.toggle('is-collapsed');
        button.setAttribute('aria-expanded', collapsed ? 'false' : 'true');
      });
    });
    navHost.querySelectorAll('.st-nav__link').forEach(function (link) {
      link.addEventListener('click', function (event) {
        event.preventDefault();
        exitSearch(true);
        showPanel(link.dataset.section, true);
      });
    });
  }

  var currentPanel = null;
  function showPanel(id, updateHash) {
    var panel = document.getElementById(id);
    if (!panel) {
      id = 'appearance';
      panel = document.getElementById(id);
    }
    if (!panel) return;
    document.querySelectorAll('[data-panel]').forEach(function (node) {
      var active = node === panel;
      node.hidden = !active;
      node.classList.toggle('is-active', active);
    });
    document.querySelectorAll('.st-nav__link').forEach(function (link) {
      var active = link.dataset.section === id;
      link.classList.toggle('is-active', active);
      if (active) {
        link.setAttribute('aria-current', 'page');
        var chapter = link.closest('.st-nav__chapter');
        if (chapter) chapter.classList.remove('is-collapsed');
      } else {
        link.removeAttribute('aria-current');
      }
    });
    currentPanel = id;
    if (updateHash !== false && window.history && window.history.replaceState) {
      window.history.replaceState(null, '', '#' + id);
    }
    var main = document.querySelector('.st-main');
    if (main && window.innerWidth < 980) {
      var offset = main.getBoundingClientRect().top + window.scrollY - 90;
      window.scrollTo({ top: Math.max(0, offset), behavior: P.get('reducedMotion') === '1' ? 'auto' : 'smooth' });
    }
    syncSummary();
  }

  /* ------------------------------------------------------------------ *
   * Search
   * ------------------------------------------------------------------ */
  var searchInput = document.getElementById('st-search');
  var searchTimer = null;

  function rowMatches(row, query) {
    var haystack = (row.dataset.search || '') + ' ' + (row.textContent || '').toLowerCase();
    return haystack.indexOf(query) !== -1;
  }

  function runSearch(query) {
    var q = query.trim().toLowerCase();
    if (!q) {
      exitSearch(false);
      return;
    }
    document.body.classList.add('is-searching');
    SECTIONS.forEach(function (section) {
      var panel = document.getElementById(section.id);
      if (!panel) return;
      panel.hidden = false;
      var visibleInPanel = 0;
      panel.querySelectorAll('.st-group').forEach(function (group) {
        var visibleInGroup = 0;
        group.querySelectorAll('.st-row').forEach(function (row) {
          var match = rowMatches(row, q);
          row.hidden = !match;
          if (match) visibleInGroup += 1;
        });
        group.hidden = visibleInGroup === 0;
        visibleInPanel += visibleInGroup;
      });
      panel.hidden = visibleInPanel === 0;
    });
    accountPanels.forEach(function (panel) { panel.hidden = true; });
    var any = SECTIONS.some(function (section) {
      var panel = document.getElementById(section.id);
      return panel && !panel.hidden;
    });
    emptyState.hidden = any;
    document.querySelectorAll('.st-nav__link').forEach(function (link) { link.classList.remove('is-active'); });
  }

  function exitSearch(refocus) {
    document.body.classList.remove('is-searching');
    SECTIONS.forEach(function (section) {
      var panel = document.getElementById(section.id);
      if (!panel) return;
      panel.querySelectorAll('.st-group, .st-row').forEach(function (node) { node.hidden = false; });
    });
    emptyState.hidden = true;
    var target = currentPanel && document.getElementById(currentPanel) ? currentPanel : 'appearance';
    if (refocus && searchInput) searchInput.value = '';
    showPanel(target, false);
  }

  if (searchInput) {
    searchInput.addEventListener('input', function () {
      window.clearTimeout(searchTimer);
      var value = searchInput.value;
      searchTimer = window.setTimeout(function () { runSearch(value); }, 120);
    });
    searchInput.addEventListener('keydown', function (event) {
      if (event.key === 'Escape') {
        searchInput.value = '';
        exitSearch(false);
        searchInput.blur();
      }
    });
  }

  /* ------------------------------------------------------------------ *
   * Live summary
   * ------------------------------------------------------------------ */
  var WALLPAPER_LABEL = { aurora: 'Аврора', hexgrid: 'Соты', dots: 'Точки', waves: 'Волны' };
  function wallpaperLabel(value) { return WALLPAPER_LABEL[value] || 'Аврора'; }

  var summaryEl = document.getElementById('st-summary');
  function syncSummary() {
    if (!summaryEl) return;
    var s = P.all();
    var chips = [
      ['Оформление', presetName(s.preset)],
      ['Тема', THEME_LABEL[s.themeMode] || 'Авто'],
      ['Фон', BG_MODE_LABEL[s.bgMode] || 'Картинка'],
      ['Обои', s.animatedWallpaper === '1' ? (wallpaperLabel(s.wallpaperStyle)) : 'Выключены'],
      ['Кнопки', BTN_STYLE_LABEL[s.buttonStyle] || 'Градиент'],
      ['Шрифт', P.fontOption(P.fontKeyFromValue(s.font)).label + ' · ' + (parseFloat(s.fontSize) || 16) + 'px'],
      ['Плотность', DENSITY_LABEL[s.density] || 'Удобная']
    ];
    summaryEl.innerHTML = chips.map(function (chip) {
      return '<span class="st-chip"><span class="st-chip__key">' + escapeHtml(chip[0]) + '</span>' + escapeHtml(chip[1]) + '</span>';
    }).join('');
  }

  /* ------------------------------------------------------------------ *
   * Sync controls
   * ------------------------------------------------------------------ */
  function syncControls() {
    SECTIONS.forEach(function (section) {
      section.groups.forEach(function (group) {
        group.rows.forEach(function (def) {
          if (!def.key) return;
          var value = P.get(def.key);
          if (def.type === 'toggle') {
            var box = document.getElementById('qx-' + def.key);
            if (box) box.checked = value === '1';
          } else if (def.type === 'select' || def.type === 'font') {
            var select = document.getElementById('qx-' + def.key);
            if (select && select.setValue) {
              select.setValue(def.type === 'font' ? P.fontKeyFromValue(value) : value);
            }
          } else if (def.type === 'range') {
            var range = document.getElementById('qx-' + def.key);
            if (range) {
              range.value = value;
              var wrap = range.closest('.st-range');
              var output = wrap && wrap.querySelector('output');
              if (output) output.textContent = rangeLabel(def, value);
              range.style.setProperty('--fill', ((parseFloat(value) - def.min) / (def.max - def.min) * 100) + '%');
            }
          } else if (def.type === 'color') {
            var color = document.getElementById('qx-' + def.key);
            if (color) {
              color.value = value;
              var label = color.closest('.st-color');
              if (label) {
                label.querySelector('.st-color__hex').textContent = String(value).toUpperCase();
                label.querySelector('.st-color__swatch').style.setProperty('--swatch', value);
              }
            }
          }
        });
      });
    });

    var presetKey = P.get('preset');
    document.querySelectorAll('.qx-preset').forEach(function (button) {
      var active = button.dataset.preset === presetKey;
      button.classList.toggle('is-active', active);
      button.setAttribute('aria-checked', active ? 'true' : 'false');
    });
    syncSummary();
  }

  /* ------------------------------------------------------------------ *
   * Actions
   * ------------------------------------------------------------------ */
  var APPEARANCE_KEYS = ['preset', 'bgColor', 'accentColor', 'accent2Color', 'bgMode', 'gradientStyle', 'bgBlur', 'artworkOpacity', 'vignette', 'texture', 'patternScale', 'patternOpacity', 'bgIntensity', 'animatedWallpaper', 'wallpaperStyle', 'wallpaperOpacity', 'wallpaperSpeed', 'glassOpacity', 'shadowIntensity', 'borderStyle', 'themeMode', 'headerStyle', 'selectionStyle'];

  function sectionKeys(section) {
    var keys = [];
    section.groups.forEach(function (group) {
      group.rows.forEach(function (def) { if (def.key) keys.push(def.key); });
    });
    return keys;
  }

  function confirmAction(question) {
    if (P.get('confirmDialogs') !== '1') return Promise.resolve(true);
    if (window.QuantixConfirm) return window.QuantixConfirm.ask(question);
    return Promise.resolve(window.confirm(question));
  }

  async function handleAction(action) {
    if (action === 'test-sound') {
      P.playSound(true);
      return;
    }
    if (action === 'reset-appearance') {
      if (!(await confirmAction('Вернуть оформление по умолчанию?'))) return;
      P.reset(APPEARANCE_KEYS);
      syncControls();
      toast('Оформление сброшено');
      return;
    }
    if (action === 'reset-all') {
      if (!(await confirmAction('Вернуть все настройки по умолчанию?'))) return;
      P.reset(Object.keys(P.DEFAULTS));
      syncControls();
      toast('Все настройки сброшены');
    }
  }

  ui.addEventListener('click', function (event) {
    var button = event.target.closest('[data-action]');
    if (button) handleAction(button.dataset.action);
  });

  ui.addEventListener('click', async function (event) {
    var reset = event.target.closest('[data-reset-section]');
    if (!reset) return;
    var section = SECTION_BY_ID[reset.dataset.resetSection];
    if (!section) return;
    if (!(await confirmAction('Сбросить раздел «' + section.title + '»?'))) return;
    P.reset(sectionKeys(section));
    syncControls();
    toast('Раздел «' + section.title + '» сброшен');
  });

  var resetAllBtn = document.getElementById('reset-all');
  if (resetAllBtn) {
    resetAllBtn.addEventListener('click', function () { handleAction('reset-all'); });
  }

  /* ------------------------------------------------------------------ *
   * Boot
   * ------------------------------------------------------------------ */
  buildNav();
  syncControls();

  /* Sync status: hero chip + the panel pill. */
  var heroSync = document.getElementById('st-sync-state');
  var SYNC_LABELS = {
    idle: 'Настройки в аккаунте',
    saving: 'Сохраняем…',
    saved: 'Сохранено в аккаунте',
    error: 'Нет связи — сохранено локально'
  };

  function updateSyncStatus() {
    var available = !!(P.sync && P.sync.available());
    var state = available ? P.sync.state() : 'idle';
    var label = SYNC_LABELS[state] || SYNC_LABELS.idle;
    if (heroSync) {
      heroSync.hidden = !available;
      heroSync.dataset.state = state;
      var text = heroSync.querySelector('.st-sync__text');
      if (text) text.textContent = label;
    }
    if (syncPanelEl) {
      var pill = syncPanelEl.querySelector('[data-sync-pill]');
      if (pill) {
        pill.textContent = label;
        pill.dataset.state = state;
      }
      var rev = syncPanelEl.querySelector('[data-sync-rev]');
      if (rev) rev.textContent = P.sync.rev ? (P.sync.rev() || 'новая') : '—';
    }
  }

  updateSyncStatus();
  document.addEventListener('quantix:prefs-sync', updateSyncStatus);
  document.addEventListener('quantix:prefs', updateSyncStatus);

  var initial = (window.location.hash || '').replace('#', '');
  showPanel(initial && document.getElementById(initial) ? initial : 'appearance', false);

  document.addEventListener('quantix:prefs', function () {
    syncControls();
    syncSummary();
  });

  window.addEventListener('hashchange', function () {
    var next = (window.location.hash || '').replace('#', '');
    if (next && document.getElementById(next)) showPanel(next, false);
  });

  document.addEventListener('keydown', function (event) {
    if (P.get('keyboardShortcuts') !== '1') return;
    var tag = event.target && event.target.tagName;
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;
    if (event.key === '/') {
      event.preventDefault();
      if (searchInput) searchInput.focus();
    }
  });
})();
