"""Содержимое библиотеки Quantix.

Тексты хранятся в трёх языках рядом друг с другом, чтобы страницы библиотеки
не зависели от клиентского JavaScript и оставались доступными без сети.
"""

from __future__ import annotations


def L(ru: str, en: str, uz: str) -> dict:
    return {"ru": ru, "en": en, "uz": uz}


SECTIONS = [
    {
        "slug": "linear-algebra",
        "symbol": "A",
        "accent": "cyan",
        "title": L("Линейная алгебра", "Linear algebra", "Chiziqli algebra"),
        "summary": L(
            "Матрицы, определители, ранг и системы линейных уравнений — язык линейных преобразований.",
            "Matrices, determinants, rank and linear systems — the language of linear transformations.",
            "Matritsalar, determinantlar, rang va chiziqli tenglamalar sistemalari — chiziqli almashtirishlar tili.",
        ),
        "theory": [
            {
                "title": L("Матрица как преобразование", "A matrix as a transformation", "Matritsa almashtirish sifatida"),
                "body": L(
                    "Матрица размера m×n задаёт линейное отображение из n-мерного пространства в m-мерное. Столбцы матрицы показывают, куда переходят базисные векторы, а умножение матрицы на вектор вычисляет образ этого вектора.",
                    "An m×n matrix defines a linear map from n-dimensional space to m-dimensional space. Its columns show where the basis vectors go, and multiplying the matrix by a vector computes the image of that vector.",
                    "m×n o‘lchamli matritsa n o‘lchamli fazodan m o‘lchamli fazoga chiziqli akslantirishni beradi. Ustunlar bazis vektorlarining qayerga o‘tishini ko‘rsatadi, matritsani vektorga ko‘paytirish esa vektor obrazini hisoblaydi.",
                ),
            },
            {
                "title": L("Определитель и обратимость", "Determinant and invertibility", "Determinant va teskarilanuvchanlik"),
                "body": L(
                    "Определитель квадратной матрицы измеряет изменение площади или объёма при преобразовании. Если det A ≠ 0, преобразование обратимо и система Ax = b имеет единственное решение. Если det A = 0, матрица вырождена и часть пространства «схлопывается».",
                    "The determinant of a square matrix measures how area or volume changes under the transformation. If det A ≠ 0, the map is invertible and Ax = b has a unique solution. If det A = 0, the matrix is singular and some directions collapse.",
                    "Kvadrat matritsaning determinanti almashtirishda yuza yoki hajm qanday o‘zgarishini o‘lchaydi. Agar det A ≠ 0 bo‘lsa, akslantirish teskarilanuvchan va Ax = b yagona yechimga ega. Agar det A = 0 bo‘lsa, matritsa xos va ba’zi yo‘nalishlar «siqiladi».",
                ),
            },
        ],
        "concepts": [
            {
                "term": L("Ранг", "Rank", "Rang"),
                "desc": L(
                    "Число линейно независимых строк (или столбцов). Ранг показывает размерность образа матрицы.",
                    "The number of linearly independent rows (or columns). Rank is the dimension of the matrix image.",
                    "Chiziqli erkli qatorlar (yoki ustunlar) soni. Rang matritsa obrazining o‘lchamidir.",
                ),
            },
            {
                "term": L("Ядро и дефект", "Kernel and nullity", "Yadro va defekt"),
                "desc": L(
                    "Ядро — решения Ax = 0. Дефект (nullity) — размерность ядра. Для матрицы n столбцов rank A + nullity A = n.",
                    "The kernel is the solution set of Ax = 0. Nullity is its dimension. For an n-column matrix, rank A + nullity A = n.",
                    "Yadro — Ax = 0 yechimlari. Defekt (nullity) — yadro o‘lchami. n ustunli matritsa uchun rank A + nullity A = n.",
                ),
            },
            {
                "term": L("Собственные значения", "Eigenvalues", "Xos qiymatlar"),
                "desc": L(
                    "Числа λ, при которых Ax = λx для ненулевого x. Они описывают направления, которые преобразование не поворачивает.",
                    "Numbers λ for which Ax = λx for a nonzero x. They describe directions that the transformation does not rotate.",
                    "Ax = λx shartni nolmas x uchun qanoatlantiruvchi λ sonlari. Ular almashtirish burmaydigan yo‘nalishlarni tavsiflaydi.",
                ),
            },
            {
                "term": L("СЛАУ", "Linear system", "Chiziqli sistema"),
                "desc": L(
                    "Система Ax = b. Метод Гаусса, правило Крамера и обратная матрица дают разные способы её решения.",
                    "A system Ax = b. Gaussian elimination, Cramer's rule and the inverse matrix give different solution methods.",
                    "Ax = b sistema. Gauss usuli, Kramer qoidasi va teskari matritsa uni yechishning turli usullarini beradi.",
                ),
            },
        ],
        "formulas": [
            {
                "name": L("Определитель 2×2", "2×2 determinant", "2×2 determinant"),
                "expr": "det [[a, b], [c, d]] = ad − bc",
                "note": L(
                    "Для матриц большего размера используйте разложение по строке или приведение к треугольному виду.",
                    "For larger matrices use cofactor expansion or row reduction to triangular form.",
                    "Kattaroq matritsalar uchun satr bo‘yicha yoyish yoki uchburchak ko‘rinishga keltirishdan foydalaning.",
                ),
            },
            {
                "name": L("Обратная матрица 2×2", "2×2 inverse", "2×2 teskari matritsa"),
                "expr": "A⁻¹ = (1 / det A) · [[d, −b], [−c, a]]",
                "note": L(
                    "Обратная матрица существует только при det A ≠ 0.",
                    "The inverse exists only when det A ≠ 0.",
                    "Teskari matritsa faqat det A ≠ 0 bo‘lganda mavjud.",
                ),
            },
            {
                "name": L("Ранг и дефект", "Rank–nullity theorem", "Rang–defekt teoremasi"),
                "expr": "rank A + nullity A = n",
                "note": L(
                    "n — число столбцов матрицы A.",
                    "n is the number of columns of A.",
                    "n — A matritsasining ustunlar soni.",
                ),
            },
            {
                "name": L("Решение через обратную", "Solution via inverse", "Teskari matritsa orqali yechim"),
                "expr": "Ax = b  ⇒  x = A⁻¹b",
                "note": L(
                    "Работает для квадратной невырожденной матрицы. Для прямоугольных систем удобнее метод Гаусса.",
                    "Works for a square nonsingular matrix. For rectangular systems, Gaussian elimination is more convenient.",
                    "Kvadrat xosmas matritsa uchun ishlaydi. To‘g‘ri to‘rtburchakli sistemalar uchun Gauss usuli qulayroq.",
                ),
            },
            {
                "name": L("Характеристическое уравнение", "Characteristic equation", "Xarakteristik tenglama"),
                "expr": "det(A − λI) = 0",
                "note": L(
                    "Корни этого уравнения — собственные значения матрицы A.",
                    "The roots of this equation are the eigenvalues of A.",
                    "Bu tenglamaning ildizlari A matritsasining xos qiymatlaridir.",
                ),
            },
        ],
        "tools": [
            {
                "id": "matrix",
                "label": L("Калькулятор матриц", "Matrix calculator", "Matritsa kalkulyatori"),
                "desc": L("Определитель, ранг, обратная, след, собственные значения и разложения.", "Determinant, rank, inverse, trace, eigenvalues and decompositions.", "Determinant, rang, teskari, iz, xos qiymatlar va yoyilmalar."),
            },
            {
                "id": "matrix-ops",
                "label": L("Арифметика матриц", "Matrix arithmetic", "Matritsa arifmetikasi"),
                "desc": L("Сложение, вычитание, умножение и умножение на скаляр.", "Addition, subtraction, multiplication and scalar multiplication.", "Qo‘shish, ayirish, ko‘paytirish va skalyarga ko‘paytirish."),
            },
            {
                "id": "matrix-system",
                "label": L("Системы уравнений", "Linear systems", "Chiziqli sistemalar"),
                "desc": L("Пошаговое решение Ax = b и приведение к ступенчатому виду.", "Step-by-step Ax = b solving and row reduction.", "Ax = b ni qadam-baqadam yechish va satrlar bo‘yicha keltirish."),
            },
        ],
        "tips": [
            L("Для определителя, обратной матрицы и собственных значений нужна квадратная матрица.", "Determinant, inverse and eigenvalues require a square matrix.", "Determinant, teskari matritsa va xos qiymatlar uchun kvadrat matritsa kerak."),
            L("Проверяйте обратимость через det A ≠ 0, прежде чем искать A⁻¹.", "Check invertibility with det A ≠ 0 before computing A⁻¹.", "A⁻¹ ni hisoblashdan oldin det A ≠ 0 orqali teskarilanuvchanlikni tekshiring."),
            L("Дроби и корни вводятся как выражения: 1/2, sqrt(2), pi.", "Fractions and roots are entered as expressions: 1/2, sqrt(2), pi.", "Kasr va ildizlar ifoda sifatida kiritiladi: 1/2, sqrt(2), pi."),
        ],
    },
    {
        "slug": "calculus",
        "symbol": "∫",
        "accent": "violet",
        "title": L("Математический анализ", "Calculus", "Matematik analiz"),
        "summary": L(
            "Пределы, производные и интегралы описывают изменение и накопление величин.",
            "Limits, derivatives and integrals describe change and accumulation.",
            "Limitlar, hosilalar va integrallar o‘zgarish hamda to‘planishni tavsiflaydi.",
        ),
        "theory": [
            {
                "title": L("Производная как скорость", "Derivative as a rate", "Hosila tezlik sifatida"),
                "body": L(
                    "Производная f′(x) — мгновенная скорость изменения функции. Геометрически это угловой коэффициент касательной. Знак производной показывает рост или убывание, а нули — возможные экстремумы.",
                    "The derivative f′(x) is the instantaneous rate of change. Geometrically it is the slope of the tangent line. Its sign shows growth or decay, and its zeros mark possible extrema.",
                    "Hosila f′(x) — funksiyaning oniy o‘zgarish tezligi. Geometrik jihatdan u urinmaning burchak koeffitsiyenti. Hosila ishorasi o‘sish yoki kamayishni, nollari esa mumkin bo‘lgan ekstremumlarni ko‘rsatadi.",
                ),
            },
            {
                "title": L("Интеграл как накопление", "Integral as accumulation", "Integral to‘planish sifatida"),
                "body": L(
                    "Определённый интеграл вычисляет площадь под графиком со знаком. Формула Ньютона–Лейбница связывает интеграл с первообразной: ∫ₐᵇ f(x) dx = F(b) − F(a).",
                    "A definite integral computes signed area under a curve. The Newton–Leibniz formula connects it with an antiderivative: ∫ₐᵇ f(x) dx = F(b) − F(a).",
                    "Aniq integral egri chiziq ostidagi ishorali yuzani hisoblaydi. Nyuton–Leybnits formulasi integralni boshlang‘ich funksiya bilan bog‘laydi: ∫ₐᵇ f(x) dx = F(b) − F(a).",
                ),
            },
        ],
        "concepts": [
            {
                "term": L("Предел", "Limit", "Limit"),
                "desc": L(
                    "Значение, к которому стремится функция при приближении аргумента к точке. Предел может не существовать или быть бесконечным.",
                    "The value a function approaches as the argument approaches a point. A limit may fail to exist or be infinite.",
                    "Argument nuqtaga yaqinlashganda funksiya intiladigan qiymat. Limit mavjud bo‘lmasligi yoki cheksiz bo‘lishi mumkin.",
                ),
            },
            {
                "term": L("Экстремум", "Extremum", "Ekstremum"),
                "desc": L(
                    "Локальный максимум или минимум. Кандидаты находятся из f′(x) = 0 или в точках, где производная не существует.",
                    "A local maximum or minimum. Candidates come from f′(x) = 0 or points where the derivative does not exist.",
                    "Lokal maksimum yoki minimum. Nomzodlar f′(x) = 0 dan yoki hosila mavjud bo‘lmagan nuqtalardan topiladi.",
                ),
            },
            {
                "term": L("Точка перегиба", "Inflection point", "Egri chiziq burilish nuqtasi"),
                "desc": L(
                    "Точка, где меняется направление выпуклости. Обычно связана с f″(x) = 0 и сменой знака второй производной.",
                    "A point where concavity changes. It is usually linked to f″(x) = 0 and a sign change of the second derivative.",
                    "Qavariqlik yo‘nalishi o‘zgaradigan nuqta. Odatda f″(x) = 0 va ikkinchi hosila ishorasining o‘zgarishi bilan bog‘liq.",
                ),
            },
            {
                "term": L("Ряд Тейлора", "Taylor series", "Teylor qatori"),
                "desc": L(
                    "Приближение функции многочленом по производным в точке. Чем больше членов, тем точнее приближение в окрестности точки.",
                    "A polynomial approximation built from derivatives at a point. More terms give a better approximation near that point.",
                    "Nuqtadagi hosilalar bo‘yicha funksiyani ko‘phad bilan yaqinlashtirish. Qancha ko‘p had bo‘lsa, nuqta atrofida yaqinlashuv shuncha aniq.",
                ),
            },
        ],
        "formulas": [
            {
                "name": L("Определение производной", "Derivative definition", "Hosila ta’rifi"),
                "expr": "f′(x) = lim(h→0) (f(x+h) − f(x)) / h",
                "note": L("Предел отношения приращений.", "Limit of the difference quotient.", "Orttirmalar nisbatining limiti."),
            },
            {
                "name": L("Степенное правило", "Power rule", "Daraja qoidasi"),
                "expr": "(xⁿ)′ = n · xⁿ⁻¹",
                "note": L("Работает для любого вещественного n при допустимых x.", "Valid for real n where the expression is defined.", "Ifoda aniqlangan x uchun ixtiyoriy haqiqiy n da o‘rinli."),
            },
            {
                "name": L("Произведение и частное", "Product and quotient", "Ko‘paytma va bo‘linma"),
                "expr": "(uv)′ = u′v + uv′;  (u/v)′ = (u′v − uv′) / v²",
                "note": L("Правило частного требует v ≠ 0.", "The quotient rule requires v ≠ 0.", "Bo‘linma qoidasi v ≠ 0 bo‘lishini talab qiladi."),
            },
            {
                "name": L("Ньютон–Лейбниц", "Newton–Leibniz", "Nyuton–Leybnits"),
                "expr": "∫ₐᵇ f(x) dx = F(b) − F(a)",
                "note": L("F — любая первообразная функции f.", "F is any antiderivative of f.", "F — f funksiyaning ixtiyoriy boshlang‘ich funksiyasi."),
            },
            {
                "name": L("Тейлор в точке a", "Taylor at a", "Teylor a nuqtada"),
                "expr": "f(x) ≈ Σ f⁽ⁿ⁾(a)(x−a)ⁿ / n!",
                "note": L("Сумма по n от 0 до выбранного порядка.", "Sum over n from 0 to the chosen order.", "n bo‘yicha 0 dan tanlangan tartibgacha yig‘indi."),
            },
        ],
        "tools": [
            {
                "id": "calc-deriv",
                "label": L("Производная", "Derivative", "Hosila"),
                "desc": L("Символьная производная и значение в точке.", "Symbolic derivative and value at a point.", "Simvolik hosila va nuqtadagi qiymat."),
            },
            {
                "id": "calc-integral",
                "label": L("Интеграл", "Integral", "Integral"),
                "desc": L("Неопределённый и определённый интеграл.", "Indefinite and definite integrals.", "Aniqmas va aniq integral."),
            },
            {
                "id": "calc-limit",
                "label": L("Пределы", "Limits", "Limitlar"),
                "desc": L("Пределы в точке, включая односторонние и бесконечные.", "Point limits, including one-sided and infinite limits.", "Nuqtadagi limitlar, bir tomonlama va cheksiz limitlar."),
            },
            {
                "id": "func-graph",
                "label": L("Исследование функции", "Function explorer", "Funksiyani tadqiq qilish"),
                "desc": L("График, нули, экстремумы, интервалы монотонности и асимптоты.", "Graph, zeros, extrema, monotonicity intervals and asymptotes.", "Grafik, nollar, ekstremumlar, monotonlik oraliqlari va asimptotalar."),
            },
        ],
        "tips": [
            L("Указывайте точку для производной, если нужно число, а не формула.", "Provide a point if you need a numeric derivative instead of a formula.", "Agar formula emas, son kerak bo‘lsa, hosila uchun nuqta kiriting."),
            L("Для численного интегрирования проверьте, что функция определена на всём отрезке.", "For numerical integration, make sure the function is defined on the whole interval.", "Raqamli integrallashda funksiya butun oraliqda aniqlanganiga ishonch hosil qiling."),
            L("В тригонометрических функциях углы задаются в радианах.", "Trigonometric functions use radians.", "Trigonometrik funksiyalarda burchaklar radianlarda beriladi."),
        ],
    },
    {
        "slug": "regression",
        "symbol": "R²",
        "accent": "pink",
        "title": L("Регрессия", "Regression", "Regressiya"),
        "summary": L(
            "Подбор зависимости по данным: прямая, полином и оценка качества модели.",
            "Fitting a relationship to data: a line, a polynomial and model quality.",
            "Ma’lumotlar bo‘yicha bog‘lanishni tanlash: to‘g‘ri chiziq, polinom va model sifati.",
        ),
        "theory": [
            {
                "title": L("Метод наименьших квадратов", "Least squares", "Eng kichik kvadratlar"),
                "body": L(
                    "Линейная регрессия ищет прямую y = kx + b, минимизирующую сумму квадратов остатков. Остаток — разница между наблюдаемым и предсказанным значением. МНК даёт явные формулы для k и b.",
                    "Linear regression finds the line y = kx + b that minimizes the sum of squared residuals. A residual is the difference between observed and predicted values. Least squares gives closed formulas for k and b.",
                    "Chiziqli regressiya y = kx + b to‘g‘ri chizig‘ini topadi va qoldiqlar kvadratlari yig‘indisini minimallashtiradi. Qoldiq — kuzatilgan va bashorat qilingan qiymatlar farqi. EKK k va b uchun aniq formulalar beradi.",
                ),
            },
            {
                "title": L("Качество модели", "Model quality", "Model sifati"),
                "body": L(
                    "Коэффициент детерминации R² показывает долю дисперсии y, объяснённую моделью. R² близок к 1 у хорошей модели, но он растёт при добавлении степеней полинома, поэтому сравнивайте также adjusted R² и ошибку RMSE.",
                    "The coefficient of determination R² is the share of y variance explained by the model. It is close to 1 for a good fit, but it grows when polynomial degree increases, so compare adjusted R² and RMSE too.",
                    "Determinatsiya koeffitsiyenti R² model tushuntirgan y dispersiyasining ulushini ko‘rsatadi. Yaxshi modelda R² 1 ga yaqin, lekin polinom darajasi oshganda u ham o‘sadi, shuning uchun adjusted R² va RMSE ni ham solishtiring.",
                ),
            },
        ],
        "concepts": [
            {
                "term": L("Остаток", "Residual", "Qoldiq"),
                "desc": L("Разность y − ŷ. Большие остатки указывают на плохое согласие модели с точкой.", "The difference y − ŷ. Large residuals indicate a poor fit at that point.", "y − ŷ farqi. Katta qoldiqlar modelning nuqtaga yomon mosligini ko‘rsatadi."),
            },
            {
                "term": L("R²", "R²", "R²"),
                "desc": L("Доля объяснённой дисперсии. Может быть отрицательным для неудачной модели вне обучающих данных.", "Share of explained variance. It can be negative for a poor model outside the training data.", "Tushuntirilgan dispersiya ulushi. O‘quv ma’lumotlaridan tashqarida yomon model uchun manfiy bo‘lishi mumkin."),
            },
            {
                "term": L("Переобучение", "Overfitting", "Ortiqcha moslashish"),
                "desc": L("Слишком сложная модель запоминает шум. Признак — высокий R² при больших ошибках на новых данных.", "An overly complex model memorizes noise. A sign is high R² with large errors on new data.", "Juda murakkab model shovqinni yodlaydi. Belgi — yangi ma’lumotlarda katta xatolar bilan birga yuqori R²."),
            },
            {
                "term": L("Степень полинома", "Polynomial degree", "Polinom darajasi"),
                "desc": L("Максимальная степень в модели. Для n точек степень должна быть меньше n.", "The highest power in the model. For n points the degree must be less than n.", "Modeldagi eng yuqori daraja. n nuqta uchun daraja n dan kichik bo‘lishi kerak."),
            },
        ],
        "formulas": [
            {
                "name": L("Линейная модель", "Linear model", "Chiziqli model"),
                "expr": "ŷ = kx + b",
                "note": L("k — наклон, b — сдвиг.", "k is the slope, b is the intercept.", "k — qiyalik, b — siljish."),
            },
            {
                "name": L("Наклон МНК", "Least-squares slope", "EKK qiyaligi"),
                "expr": "k = Σ(xᵢ−x̄)(yᵢ−ȳ) / Σ(xᵢ−x̄)²",
                "note": L("Знаменатель должен быть отличен от нуля.", "The denominator must be nonzero.", "Maxraj noldan farqli bo‘lishi kerak."),
            },
            {
                "name": L("Сдвиг МНК", "Least-squares intercept", "EKK siljishi"),
                "expr": "b = ȳ − kx̄",
                "note": L("Прямая проходит через точку средних (x̄, ȳ).", "The line passes through the means (x̄, ȳ).", "To‘g‘ri chiziq o‘rtacha nuqta (x̄, ȳ) orqali o‘tadi."),
            },
            {
                "name": L("Коэффициент детерминации", "Coefficient of determination", "Determinatsiya koeffitsiyenti"),
                "expr": "R² = 1 − SSres / SStot",
                "note": L("SSres — сумма квадратов остатков, SStot — общая дисперсия.", "SSres is the residual sum of squares, SStot is the total sum of squares.", "SSres — qoldiqlar kvadratlari yig‘indisi, SStot — umumiy kvadratlar yig‘indisi."),
            },
            {
                "name": L("RMSE", "RMSE", "RMSE"),
                "expr": "RMSE = √(Σ(yᵢ−ŷᵢ)² / n)",
                "note": L("Средняя ошибка в единицах y.", "Average error in units of y.", "y birliklaridagi o‘rtacha xato."),
            },
        ],
        "tools": [
            {
                "id": "reg",
                "label": L("Линейная регрессия", "Linear regression", "Chiziqli regressiya"),
                "desc": L("Прямая, R², MSE и остатки.", "Line, R², MSE and residuals.", "To‘g‘ri chiziq, R², MSE va qoldiqlar."),
            },
            {
                "id": "reg-poly",
                "label": L("Полиномиальная регрессия", "Polynomial regression", "Polinomial regressiya"),
                "desc": L("Подбор кривой заданной степени с диагностикой.", "Fit a curve of a chosen degree with diagnostics.", "Tanlangan darajadagi egri chiziqni diagnostika bilan tanlash."),
            },
        ],
        "tips": [
            L("Нужно минимум две точки; для полинома степени d — больше d точек.", "At least two points are needed; for degree d use more than d points.", "Kamida ikki nuqta kerak; d daraja uchun d dan ko‘p nuqta kerak."),
            L("Выбросы сильно влияют на МНК — проверяйте остатки.", "Outliers strongly affect least squares — inspect residuals.", "Chetki qiymatlar EKK ga kuchli ta’sir qiladi — qoldiqlarni tekshiring."),
            L("Не сравнивайте R² моделей с разным числом параметров без adjusted R².", "Do not compare R² across models with different parameter counts without adjusted R².", "Turli parametr sonli modellarning R² sini adjusted R² siz solishtirmang."),
        ],
    },
    {
        "slug": "geometry",
        "symbol": "△",
        "accent": "warm",
        "title": L("Геометрия", "Geometry", "Geometriya"),
        "summary": L(
            "Векторы, расстояния, площади и объёмы на плоскости и в пространстве.",
            "Vectors, distances, areas and volumes in the plane and in space.",
            "Tekislik va fazoda vektorlar, masofalar, yuzalar va hajmlar.",
        ),
        "theory": [
            {
                "title": L("Векторная геометрия", "Vector geometry", "Vektor geometriyasi"),
                "body": L(
                    "Вектор задаёт направление и длину. Скалярное произведение измеряет проекцию и угол, векторное произведение даёт перпендикуляр и площадь параллелограмма. Эти операции превращают геометрические задачи в вычисления с координатами.",
                    "A vector has direction and length. The dot product measures projection and angle; the cross product gives a perpendicular vector and the parallelogram area. These operations turn geometry into coordinate computations.",
                    "Vektor yo‘nalish va uzunlikka ega. Skalyar ko‘paytma proyeksiya va burchakni o‘lchaydi, vektor ko‘paytma perpendikulyar va parallelogramm yuzasini beradi. Bu amallar geometriyani koordinatalar hisobiga aylantiradi.",
                ),
            },
            {
                "title": L("Планиметрия и стереометрия", "Plane and solid geometry", "Planimetriya va stereometriya"),
                "body": L(
                    "В планиметрии изучаются треугольники, окружности и прямоугольники; в стереометрии — сферы, цилиндры, конусы и параллелепипеды. Формулы площади и объёма позволяют быстро проверить решение и оценить масштаб.",
                    "Plane geometry studies triangles, circles and rectangles; solid geometry studies spheres, cylinders, cones and boxes. Area and volume formulas help verify solutions and estimate scale.",
                    "Planimetriya uchburchak, aylana va to‘g‘ri to‘rtburchakni; stereometriya shar, silindr, konus va parallelepipedni o‘rganadi. Yuza va hajm formulalari yechimni tekshirish hamda masshtabni baholashga yordam beradi.",
                ),
            },
        ],
        "concepts": [
            {
                "term": L("Скалярное произведение", "Dot product", "Skalyar ko‘paytma"),
                "desc": L("u·v = |u||v|cos θ. Равно нулю для перпендикулярных векторов.", "u·v = |u||v|cos θ. It is zero for perpendicular vectors.", "u·v = |u||v|cos θ. Perpendikulyar vektorlar uchun nolga teng."),
            },
            {
                "term": L("Векторное произведение", "Cross product", "Vektor ko‘paytma"),
                "desc": L("Определено в 3D; длина равна площади параллелограмма, направление перпендикулярно обоим векторам.", "Defined in 3D; its length is the parallelogram area and its direction is perpendicular to both vectors.", "3D da aniqlanadi; uzunligi parallelogramm yuzasiga teng, yo‘nalishi ikkala vektorga perpendikulyar."),
            },
            {
                "term": L("Расстояние до прямой", "Distance to a line", "To‘g‘ri chiziqgacha masofa"),
                "desc": L("Кратчайшее расстояние от точки до прямой; вычисляется через проекцию или векторное произведение.", "The shortest distance from a point to a line; computed via projection or cross product.", "Nuqtadan to‘g‘ri chiziqgacha eng qisqa masofa; proyeksiya yoki vektor ko‘paytma orqali hisoblanadi."),
            },
            {
                "term": L("Объём", "Volume", "Hajm"),
                "desc": L("Мера трёхмерной области. Для призмы V = S·h, для пирамиды и конуса — V = S·h/3.", "A measure of a 3D region. For a prism V = S·h; for a pyramid or cone V = S·h/3.", "Uch o‘lchamli sohaning o‘lchovi. Prizma uchun V = S·h, piramida va konus uchun V = S·h/3."),
            },
        ],
        "formulas": [
            {
                "name": L("Длина вектора", "Vector length", "Vektor uzunligi"),
                "expr": "|u| = √(u₁² + u₂² + u₃²)",
                "note": L("Для 2D уберите третью координату.", "For 2D omit the third coordinate.", "2D uchun uchinchi koordinatani tashlab yuboring."),
            },
            {
                "name": L("Угол между векторами", "Angle between vectors", "Vektorlar orasidagi burchak"),
                "expr": "cos θ = (u·v) / (|u||v|)",
                "note": L("Векторы должны быть ненулевыми.", "Both vectors must be nonzero.", "Ikkala vektor ham nolmas bo‘lishi kerak."),
            },
            {
                "name": L("Площадь треугольника", "Triangle area", "Uchburchak yuzasi"),
                "expr": "S = √(p(p−a)(p−b)(p−c)),  p = (a+b+c)/2",
                "note": L("Формула Герона; стороны должны удовлетворять неравенству треугольника.", "Heron's formula; sides must satisfy the triangle inequality.", "Geron formulasi; tomonlar uchburchak tengsizligini qanoatlantirishi kerak."),
            },
            {
                "name": L("Длина окружности и площадь круга", "Circle circumference and area", "Aylana uzunligi va doira yuzasi"),
                "expr": "C = 2πr;  S = πr²",
                "note": L("r — радиус.", "r is the radius.", "r — radius."),
            },
            {
                "name": L("Сфера и цилиндр", "Sphere and cylinder", "Shar va silindr"),
                "expr": "Vсферы = 4πr³/3;  Vцил. = πr²h",
                "note": L("Площадь поверхности сферы: 4πr².", "Sphere surface area: 4πr².", "Shar sirti yuzasi: 4πr²."),
            },
        ],
        "tools": [
            {
                "id": "vec-ops",
                "label": L("Векторные операции", "Vector operations", "Vektor amallari"),
                "desc": L("Длина, сумма, скалярное и векторное произведение, угол.", "Length, sum, dot and cross products, angle.", "Uzunlik, yig‘indi, skalyar va vektor ko‘paytmalar, burchak."),
            },
            {
                "id": "vec-geo",
                "label": L("Аналитическая геометрия", "Analytic geometry", "Analitik geometriya"),
                "desc": L("Расстояния, середина отрезка, площадь треугольника и уравнение прямой.", "Distances, midpoint, triangle area and line equation.", "Masofalar, kesma o‘rtasi, uchburchak yuzasi va to‘g‘ri chiziq tenglamasi."),
            },
            {
                "id": "planimetry",
                "label": L("Планиметрия", "Plane geometry", "Planimetriya"),
                "desc": L("Треугольник, окружность и прямоугольник.", "Triangle, circle and rectangle.", "Uchburchak, aylana va to‘g‘ri to‘rtburchak."),
            },
            {
                "id": "stereometry",
                "label": L("Стереометрия", "Solid geometry", "Stereometriya"),
                "desc": L("Сфера, цилиндр, конус и параллелепипед.", "Sphere, cylinder, cone and box.", "Shar, silindr, konus va parallelepiped."),
            },
        ],
        "tips": [
            L("Векторное произведение определено только для трёхмерных векторов.", "The cross product is defined only for 3D vectors.", "Vektor ko‘paytma faqat 3D vektorlar uchun aniqlangan."),
            L("Проверяйте, что длины и углы заданы в одних единицах.", "Check that lengths and angles use consistent units.", "Uzunlik va burchaklar bir xil birliklarda berilganini tekshiring."),
            L("Для треугольника сначала проверьте неравенство a + b > c.", "For a triangle, first check a + b > c.", "Uchburchak uchun avval a + b > c tengsizligini tekshiring."),
        ],
    },
    {
        "slug": "probability",
        "symbol": "P",
        "accent": "cool",
        "title": L("Вероятность и статистика", "Probability & statistics", "Ehtimollik va statistika"),
        "summary": L(
            "Комбинаторика, распределения, описательные статистики и формула Байеса.",
            "Combinatorics, distributions, descriptive statistics and Bayes' formula.",
            "Kombinatorika, taqsimotlar, tavsifiy statistika va Bayes formulasi.",
        ),
        "theory": [
            {
                "title": L("Случайные события", "Random events", "Tasodifiy hodisalar"),
                "body": L(
                    "Вероятность — число от 0 до 1, измеряющее шанс события. Для равновозможных исходов P(A) = |A| / |Ω|. Комбинаторика помогает посчитать число благоприятных и общих исходов без перебора.",
                    "Probability is a number from 0 to 1 measuring the chance of an event. For equally likely outcomes, P(A) = |A| / |Ω|. Combinatorics counts favorable and total outcomes without listing them.",
                    "Ehtimollik — hodisa imkoniyatini o‘lchaydigan 0 dan 1 gacha son. Teng imkoniyatli natijalar uchun P(A) = |A| / |Ω|. Kombinatorika qulay va umumiy natijalarni sanashga yordam beradi.",
                ),
            },
            {
                "title": L("Распределения и данные", "Distributions and data", "Taqsimotlar va ma’lumotlar"),
                "body": L(
                    "Биномиальное распределение считает число успехов в n независимых испытаниях, нормальное описывает симметричный разброс вокруг среднего. Описательная статистика summarises данные: среднее, медиана, квартили и разброс.",
                    "The binomial distribution counts successes in n independent trials; the normal distribution describes symmetric spread around a mean. Descriptive statistics summarizes data with mean, median, quartiles and spread.",
                    "Binom taqsimoti n ta mustaqil sinovdagi muvaffaqiyatlar sonini sanaydi, normal taqsimot o‘rtacha atrofidagi simmetrik tarqalishni tavsiflaydi. Tavsifiy statistika ma’lumotlarni o‘rtacha, mediana, kvartillar va tarqoqlik bilan umumlashtiradi.",
                ),
            },
        ],
        "concepts": [
            {
                "term": L("Перестановки и сочетания", "Permutations and combinations", "O‘rin almashtirish va kombinatsiyalar"),
                "desc": L("Перестановки учитывают порядок, сочетания — нет. C(n,k) = n! / (k!(n−k)!).", "Permutations care about order; combinations do not. C(n,k) = n! / (k!(n−k)!).", "O‘rin almashtirish tartibni hisobga oladi, kombinatsiyalar yo‘q. C(n,k) = n! / (k!(n−k)!)."),
            },
            {
                "term": L("Математическое ожидание", "Expected value", "Matematik kutilma"),
                "desc": L("Среднее значение случайной величины с учётом вероятностей исходов.", "The probability-weighted average value of a random variable.", "Tasodifiy miqdorning ehtimolliklar bilan o‘rtachalashgan qiymati."),
            },
            {
                "term": L("Дисперсия", "Variance", "Dispersiya"),
                "desc": L("Мера разброса вокруг среднего. Стандартное отклонение — корень из дисперсии.", "A measure of spread around the mean. Standard deviation is its square root.", "O‘rtacha atrofidagi tarqoqlik o‘lchovi. Standart og‘ish uning kvadrat ildizi."),
            },
            {
                "term": L("Формула Байеса", "Bayes' formula", "Bayes formulasi"),
                "desc": L("Обновляет вероятность гипотезы после наблюдения события. Особенно полезна в диагностике.", "Updates a hypothesis probability after observing an event. Especially useful in diagnostics.", "Hodisani kuzatgandan so‘ng gipoteza ehtimolligini yangilaydi. Ayniqsa diagnostikada foydali."),
            },
        ],
        "formulas": [
            {
                "name": L("Сочетания", "Combinations", "Kombinatsiyalar"),
                "expr": "C(n,k) = n! / (k!(n−k)!)",
                "note": L("Порядок не важен; 0 ≤ k ≤ n.", "Order does not matter; 0 ≤ k ≤ n.", "Tartib muhim emas; 0 ≤ k ≤ n."),
            },
            {
                "name": L("Биномиальная вероятность", "Binomial probability", "Binom ehtimolligi"),
                "expr": "P(X=k) = C(n,k) pᵏ (1−p)ⁿ⁻ᵏ",
                "note": L("n независимых испытаний, вероятность успеха p.", "n independent trials, success probability p.", "n ta mustaqil sinov, muvaffaqiyat ehtimolligi p."),
            },
            {
                "name": L("Нормальная плотность", "Normal density", "Normal zichlik"),
                "expr": "φ(x) = 1/(σ√(2π)) · e^(−(x−μ)²/(2σ²))",
                "note": L("μ — среднее, σ > 0 — стандартное отклонение.", "μ is the mean, σ > 0 is the standard deviation.", "μ — o‘rtacha, σ > 0 — standart og‘ish."),
            },
            {
                "name": L("Байес", "Bayes", "Bayes"),
                "expr": "P(A|B) = P(B|A)P(A) / P(B)",
                "note": L("P(B) = P(B|A)P(A) + P(B|¬A)P(¬A).", "P(B) = P(B|A)P(A) + P(B|¬A)P(¬A).", "P(B) = P(B|A)P(A) + P(B|¬A)P(¬A)."),
            },
            {
                "name": L("Среднее и дисперсия", "Mean and variance", "O‘rtacha va dispersiya"),
                "expr": "x̄ = Σxᵢ/n;  s² = Σ(xᵢ−x̄)²/(n−1)",
                "note": L("Выборочная дисперсия использует n−1; генеральная — n.", "Sample variance uses n−1; population variance uses n.", "Tanlanma dispersiya n−1, bosh to‘plam dispersiyasi n dan foydalanadi."),
            },
        ],
        "tools": [
            {
                "id": "prob-comb",
                "label": L("Комбинаторика", "Combinatorics", "Kombinatorika"),
                "desc": L("Факториал, перестановки, размещения и сочетания.", "Factorial, permutations, arrangements and combinations.", "Faktorial, o‘rin almashtirish, joylashtirish va kombinatsiyalar."),
            },
            {
                "id": "prob-binomial",
                "label": L("Биномиальное распределение", "Binomial distribution", "Binom taqsimoti"),
                "desc": L("PMF, CDF, коэффициент и параметры распределения.", "PMF, CDF, coefficient and distribution parameters.", "PMF, CDF, koeffitsiyent va taqsimot parametrlari."),
            },
            {
                "id": "prob-normal",
                "label": L("Нормальное распределение", "Normal distribution", "Normal taqsimot"),
                "desc": L("Плотность и функция распределения в точке.", "Density and cumulative probability at a point.", "Nuqtadagi zichlik va taqsimot funksiyasi."),
            },
            {
                "id": "prob-stats",
                "label": L("Описательная статистика", "Descriptive statistics", "Tavsifiy statistika"),
                "desc": L("Среднее, медиана, мода, квартили, дисперсия и размах.", "Mean, median, mode, quartiles, variance and range.", "O‘rtacha, mediana, moda, kvartillar, dispersiya va qamrov."),
            },
            {
                "id": "prob-bayes",
                "label": L("Формула Байеса", "Bayes' formula", "Bayes formulasi"),
                "desc": L("Апостериорная вероятность по чувствительности и специфичности.", "Posterior probability from sensitivity and specificity.", "Sezgirlik va spesifiklik bo‘yicha a posteriori ehtimollik."),
            },
            {
                "id": "prob-sim",
                "label": L("Симуляция", "Simulation", "Simulyatsiya"),
                "desc": L("Экспериментальные частоты против теоретических вероятностей.", "Empirical frequencies versus theoretical probabilities.", "Empirik chastotalar va nazariy ehtimolliklar."),
            },
        ],
        "tips": [
            L("Все вероятности должны лежать в диапазоне [0, 1].", "All probabilities must lie in [0, 1].", "Barcha ehtimolliklar [0, 1] oralig‘ida bo‘lishi kerak."),
            L("Для сочетаний k не может быть больше n.", "For combinations, k cannot exceed n.", "Kombinatsiyalar uchun k n dan katta bo‘lolmaydi."),
            L("Различайте выборочную и генеральную дисперсию.", "Distinguish sample and population variance.", "Tanlanma va bosh to‘plam dispersiyasini farqlang."),
        ],
    },
    {
        "slug": "numerical-methods",
        "symbol": "≈",
        "accent": "mint",
        "title": L("Численные методы", "Numerical methods", "Raqamli usullar"),
        "summary": L(
            "Приближённые алгоритмы для корней, интегралов, производных, интерполяции и ОДУ.",
            "Approximate algorithms for roots, integrals, derivatives, interpolation and ODEs.",
            "Ildizlar, integrallar, hosilalar, interpolyatsiya va ODE uchun taqribiy algoritmlar.",
        ),
        "theory": [
            {
                "title": L("Зачем нужны приближения", "Why approximations", "Nega yaqinlashuv kerak"),
                "body": L(
                    "Многие уравнения и интегралы не имеют простой аналитической формулы. Численные методы строят последовательность приближений, которая сходится к ответу. Важно контролировать погрешность, число итераций и устойчивость.",
                    "Many equations and integrals have no simple closed form. Numerical methods build a sequence of approximations converging to the answer. It is important to control error, iteration count and stability.",
                    "Ko‘p tenglama va integrallar oddiy analitik formulaga ega emas. Raqamli usullar javobga yaqinlashuvchi ketma-ketlik quradi. Xato, iteratsiyalar soni va turg‘unlikni nazorat qilish muhim.",
                ),
            },
            {
                "title": L("Локальная и глобальная ошибка", "Local and global error", "Lokal va global xato"),
                "body": L(
                    "Метод может быть точным на одном шаге, но накапливать ошибку на длинном интервале. Уменьшение шага обычно повышает точность, но увеличивает время вычислений и может усилить округление.",
                    "A method may be accurate on one step yet accumulate error over a long interval. Smaller steps usually improve accuracy but increase runtime and may amplify rounding.",
                    "Usul bir qadamda aniq bo‘lishi mumkin, lekin uzoq oraliqda xato to‘planadi. Kichik qadam odatda aniqlikni oshiradi, ammo hisoblash vaqtini ko‘paytiradi va yaxlitlash xatosini kuchaytirishi mumkin.",
                ),
            },
        ],
        "concepts": [
            {
                "term": L("Метод бисекции", "Bisection", "Biseksiya"),
                "desc": L("Делит отрезок пополам, сохраняя смену знака. Надёжен, но сходится линейно.", "Halves an interval while keeping a sign change. Reliable but linearly convergent.", "Ishora o‘zgarishini saqlab, oraliqni ikkiga bo‘ladi. Ishonchli, lekin chiziqli yaqinlashadi."),
            },
            {
                "term": L("Метод Ньютона", "Newton's method", "Nyuton usuli"),
                "desc": L("Использует касательную и производную. Быстро сходится вблизи корня, но чувствителен к началу.", "Uses the tangent and derivative. Fast near a root but sensitive to the initial guess.", "Urinma va hosiladan foydalanadi. Ildiz yaqinida tez yaqinlashadi, lekin boshlang‘ich qiymatga sezgir."),
            },
            {
                "term": L("Квадратура", "Quadrature", "Kvadratura"),
                "desc": L("Численное интегрирование: трапеции, Симпсон и другие формулы.", "Numerical integration: trapezoid, Simpson and other rules.", "Raqamli integrallash: trapetsiya, Simpson va boshqa formulalar."),
            },
            {
                "term": L("Интерполяция", "Interpolation", "Interpolyatsiya"),
                "desc": L("Построение функции, проходящей через заданные точки. Лагранж и Ньютон дают один и тот же многочлен.", "Constructing a function through given points. Lagrange and Newton forms give the same polynomial.", "Berilgan nuqtalardan o‘tuvchi funksiya qurish. Lagranj va Nyuton shakllari bir xil ko‘phadni beradi."),
            },
        ],
        "formulas": [
            {
                "name": L("Оценка бисекции", "Bisection error", "Biseksiya xatosi"),
                "expr": "|xₙ − x*| ≤ (b−a) / 2ⁿ",
                "note": L("После n делений отрезка.", "After n halvings of the interval.", "Oraliq n marta ikkiga bo‘lingandan keyin."),
            },
            {
                "name": L("Итерация Ньютона", "Newton iteration", "Nyuton iteratsiyasi"),
                "expr": "xₙ₊₁ = xₙ − f(xₙ) / f′(xₙ)",
                "note": L("Требуется f′(xₙ) ≠ 0.", "Requires f′(xₙ) ≠ 0.", "f′(xₙ) ≠ 0 talab qilinadi."),
            },
            {
                "name": L("Метод трапеций", "Trapezoidal rule", "Trapetsiya qoidasi"),
                "expr": "∫ₐᵇ f ≈ h/2 · [f₀ + 2f₁ + … + 2fₙ₋₁ + fₙ]",
                "note": L("h = (b−a)/n.", "h = (b−a)/n.", "h = (b−a)/n."),
            },
            {
                "name": L("Метод Симпсона", "Simpson's rule", "Simpson qoidasi"),
                "expr": "∫ₐᵇ f ≈ h/3 · [f₀ + 4f₁ + 2f₂ + … + fₙ]",
                "note": L("Обычно требует чётного n.", "Usually requires even n.", "Odatda juft n talab qiladi."),
            },
            {
                "name": L("Эйлер и Рунге–Кутта", "Euler and Runge–Kutta", "Eyler va Runge–Kutta"),
                "expr": "yₙ₊₁ = yₙ + h·f(xₙ,yₙ)  (Euler)",
                "note": L("RK4 использует четыре наклона на шаг и точнее.", "RK4 uses four slopes per step and is more accurate.", "RK4 har qadamda to‘rt qiyalikdan foydalanadi va aniqroq."),
            },
        ],
        "tools": [
            {
                "id": "num-bisection",
                "label": L("Метод бисекции", "Bisection method", "Biseksiya usuli"),
                "desc": L("Корень уравнения на отрезке со сменой знака.", "Root on an interval with a sign change.", "Ishora o‘zgaradigan oraliqdagi ildiz."),
            },
            {
                "id": "num-newton",
                "label": L("Метод Ньютона", "Newton's method", "Nyuton usuli"),
                "desc": L("Быстрый поиск корня по функции и производной.", "Fast root finding from function and derivative.", "Funksiya va hosila bo‘yicha tez ildiz topish."),
            },
            {
                "id": "num-integrate",
                "label": L("Численное интегрирование", "Numerical integration", "Raqamli integrallash"),
                "desc": L("Трапеции и Симпсон для определённого интеграла.", "Trapezoid and Simpson for a definite integral.", "Aniq integral uchun trapetsiya va Simpson."),
            },
            {
                "id": "num-diff",
                "label": L("Численная производная", "Numerical derivative", "Raqamli hosila"),
                "desc": L("Сравнение приближения с точной производной.", "Compare the approximation with the exact derivative.", "Yaqinlashuvni aniq hosila bilan solishtirish."),
            },
            {
                "id": "num-interp",
                "label": L("Интерполяция", "Interpolation", "Interpolyatsiya"),
                "desc": L("Многочлен Лагранжа по таблице точек.", "Lagrange polynomial through a table of points.", "Nuqtalar jadvali bo‘yicha Lagranj ko‘phadi."),
            },
            {
                "id": "num-ode",
                "label": L("Дифференциальные уравнения", "Differential equations", "Differensial tenglamalar"),
                "desc": L("Численное решение y′ = f(x,y) методами Эйлера и RK4.", "Numerical solution of y′ = f(x,y) with Euler and RK4.", "y′ = f(x,y) ni Eyler va RK4 bilan raqamli yechish."),
            },
        ],
        "tips": [
            L("Для бисекции нужен отрезок, где f(a) и f(b) имеют разные знаки.", "Bisection needs an interval where f(a) and f(b) have opposite signs.", "Biseksiya uchun f(a) va f(b) turli ishorali bo‘lgan oraliq kerak."),
            L("Для Ньютона выбирайте начальное приближение рядом с корнем.", "For Newton's method, choose an initial guess near the root.", "Nyuton usuli uchun boshlang‘ich qiymatni ildizga yaqin tanlang."),
            L("Для Симпсона используйте чётное число подынтервалов.", "Use an even number of subintervals for Simpson's rule.", "Simpson qoidasi uchun qism oraliqlar soni juft bo‘lsin."),
        ],
    },
]

SECTION_MAP = {section["slug"]: section for section in SECTIONS}


# =============================================================================
# «С нуля» и разобранные примеры
# =============================================================================
# Материал ниже дополняет базовые разделы: короткие объяснения для новичков,
# пошаговые примеры с ответом и пояснением «почему это работает», а также
# дополнительные теория, понятия, формулы и советы.

LEARNING = {
    "linear-algebra": {
        "basics": [
            {
                "title": L("Что такое матрица", "What a matrix is", "Matritsa nima"),
                "body": L(
                    "Матрица — это прямоугольная таблица чисел. Размер m×n означает m строк и n столбцов. Элемент aᵢⱼ стоит в строке i и столбце j. Квадратная матрица имеет одинаковое число строк и столбцов, а вектор — это матрица из одного столбца.",
                    "A matrix is a rectangular table of numbers. Size m×n means m rows and n columns. The entry aᵢⱼ sits in row i and column j. A square matrix has equal numbers of rows and columns, and a vector is a matrix with a single column.",
                    "Matritsa — bu sonlardan iborat to‘g‘ri to‘rtburchak jadval. m×n o‘lcham m satr va n ustunni bildiradi. aᵢⱼ elementi i-satr va j-ustunda turadi. Kvadrat matritsada satr va ustunlar soni teng, vektor esa bitta ustunli matritsadir.",
                ),
            },
            {
                "title": L("Три действия для старта", "Three operations to start with", "Boshlash uchun uchta amal"),
                "body": L(
                    "Сложение и вычитание работают только для матриц одинакового размера: складываем элементы на одинаковых местах. Умножение на число k умножает каждый элемент на k. При умножении A·B число столбцов A должно совпадать с числом строк B — иначе произведение не определено.",
                    "Addition and subtraction work only for matrices of the same size: add entries in the same positions. Multiplying by a scalar k multiplies every entry by k. For A·B the number of columns of A must equal the number of rows of B, otherwise the product is undefined.",
                    "Qo‘shish va ayirish faqat bir xil o‘lchamli matritsalar uchun ishlaydi: bir xil joydagi elementlarni qo‘shamiz. k songa ko‘paytirish har bir elementni k ga ko‘paytiradi. A·B uchun A ustunlari soni B satrlari soniga teng bo‘lishi shart, aks holda ko‘paytma aniqlanmagan.",
                ),
            },
        ],
        "examples": [
            {
                "title": L("Решаем систему 2×2", "Solving a 2×2 system", "2×2 sistemani yechish"),
                "problem": L(
                    "Решите систему: 2x + y = 5, x − y = 1.",
                    "Solve the system: 2x + y = 5, x − y = 1.",
                    "Sistemani yeching: 2x + y = 5, x − y = 1.",
                ),
                "steps": [
                    L(
                        "Записываем расширенную матрицу: строка коэффициентов и столбец правой части.",
                        "Write the augmented matrix: the coefficient rows and the right-hand side column.",
                        "Kengaytirilgan matritsani yozamiz: koeffitsiyentlar satrlari va o‘ng tomon ustuni.",
                    ),
                    L(
                        "Вычитаем удвоенную вторую строку из первой: 2x+y − 2(x−y) = 5 − 2·1, получаем 3y = 3, то есть y = 1.",
                        "Subtract twice the second row from the first: 2x+y − 2(x−y) = 5 − 2·1, so 3y = 3 and y = 1.",
                        "Birinchi satrdan ikkinchisining ikkilanganini ayiramiz: 2x+y − 2(x−y) = 5 − 2·1, natijada 3y = 3, ya’ni y = 1.",
                    ),
                    L(
                        "Подставляем y = 1 в x − y = 1: x − 1 = 1, значит x = 2.",
                        "Substitute y = 1 into x − y = 1: x − 1 = 1, so x = 2.",
                        "y = 1 ni x − y = 1 ga qo‘yamiz: x − 1 = 1, demak x = 2.",
                    ),
                ],
                "answer": L("x = 2, y = 1.", "x = 2, y = 1.", "x = 2, y = 1."),
                "why": L(
                    "Мы выполняли элементарные преобразования строк. Они не меняют множество решений системы, поэтому ответ остаётся тем же, что и у исходной системы.",
                    "We used elementary row operations. They do not change the solution set, so the answer is the same as for the original system.",
                    "Biz satrlarning elementar almashtirishlarini bajardik. Ular sistema yechimlari to‘plamini o‘zgartirmaydi, shuning uchun javob dastlabki sistema bilan bir xil.",
                ),
            },
            {
                "title": L("Определитель и обратная матрица", "Determinant and inverse", "Determinant va teskari matritsa"),
                "problem": L(
                    "Для A = [[2, 1], [1, 3]] найдите det A и A⁻¹.",
                    "For A = [[2, 1], [1, 3]] find det A and A⁻¹.",
                    "A = [[2, 1], [1, 3]] uchun det A va A⁻¹ ni toping.",
                ),
                "steps": [
                    L(
                        "Определитель 2×2: det A = ad − bc = 2·3 − 1·1 = 5.",
                        "The 2×2 determinant: det A = ad − bc = 2·3 − 1·1 = 5.",
                        "2×2 determinant: det A = ad − bc = 2·3 − 1·1 = 5.",
                    ),
                    L(
                        "Меняем местами диагональные элементы и меняем знаки у внедиагональных: [[3, −1], [−1, 2]].",
                        "Swap the diagonal entries and flip the signs of the off-diagonal ones: [[3, −1], [−1, 2]].",
                        "Diagonal elementlarni almashtiramiz va diagonaldan tashqari elementlarning ishorasini o‘zgartiramiz: [[3, −1], [−1, 2]].",
                    ),
                    L(
                        "Делим на det A: A⁻¹ = (1/5)·[[3, −1], [−1, 2]].",
                        "Divide by det A: A⁻¹ = (1/5)·[[3, −1], [−1, 2]].",
                        "det A ga bo‘lamiz: A⁻¹ = (1/5)·[[3, −1], [−1, 2]].",
                    ),
                ],
                "answer": L(
                    "det A = 5, A⁻¹ = [[3/5, −1/5], [−1/5, 2/5]].",
                    "det A = 5, A⁻¹ = [[3/5, −1/5], [−1/5, 2/5]].",
                    "det A = 5, A⁻¹ = [[3/5, −1/5], [−1/5, 2/5]].",
                ),
                "why": L(
                    "Обратная матрица «отменяет» преобразование: A·A⁻¹ = I. Она существует только при det A ≠ 0; при det A = 0 деление на определитель невозможно.",
                    "The inverse undoes the transformation: A·A⁻¹ = I. It exists only when det A ≠ 0; when det A = 0 division by the determinant is impossible.",
                    "Teskari matritsa almashtirishni «bekor qiladi»: A·A⁻¹ = I. U faqat det A ≠ 0 bo‘lganda mavjud; det A = 0 bo‘lsa, determinantga bo‘lish mumkin emas.",
                ),
            },
        ],
    },
    "calculus": {
        "basics": [
            {
                "title": L("Производная простыми словами", "Derivative in plain words", "Hosila oddiy so‘zlar bilan"),
                "body": L(
                    "Производная показывает, насколько быстро меняется функция. Если f′(x) > 0, график растёт; если f′(x) < 0 — убывает. В точке, где производная равна нулю, график может иметь вершину (максимум или минимум).",
                    "The derivative shows how fast a function changes. If f′(x) > 0 the graph grows; if f′(x) < 0 it decreases. Where the derivative is zero the graph may have a peak or a valley (maximum or minimum).",
                    "Hosila funksiya qanchalik tez o‘zgarishini ko‘rsatadi. f′(x) > 0 bo‘lsa grafik o‘sadi; f′(x) < 0 bo‘lsa kamayadi. Hosila nolga teng bo‘lgan nuqtada grafik cho‘qqi yoki vodiyga (maksimum yoki minimumga) ega bo‘lishi mumkin.",
                ),
            },
            {
                "title": L("Интеграл простыми словами", "Integral in plain words", "Integral oddiy so‘zlar bilan"),
                "body": L(
                    "Интеграл собирает маленькие кусочки в целое: площадь под графиком, пройденный путь, накопленную сумму. Определённый интеграл считает площадь со знаком, а неопределённый — восстанавливает первообразную.",
                    "An integral accumulates small pieces into a whole: area under a curve, distance travelled, a running total. A definite integral computes signed area, while an indefinite integral recovers an antiderivative.",
                    "Integral kichik bo‘laklarni butunga yig‘adi: egri chiziq ostidagi yuza, bosib o‘tilgan yo‘l, to‘plangan summa. Aniq integral ishorali yuzani hisoblaydi, noaniq integral esa boshlang‘ich funksiyani tiklaydi.",
                ),
            },
        ],
        "examples": [
            {
                "title": L("Производная и экстремумы", "Derivative and extrema", "Hosila va ekstremumlar"),
                "problem": L(
                    "Найдите производную f(x) = x³ − 3x и точки экстремума.",
                    "Find the derivative of f(x) = x³ − 3x and its extrema.",
                    "f(x) = x³ − 3x hosilasini va ekstremum nuqtalarini toping.",
                ),
                "steps": [
                    L(
                        "Дифференцируем по степенному правилу: f′(x) = 3x² − 3.",
                        "Differentiate with the power rule: f′(x) = 3x² − 3.",
                        "Daraja qoidasi bo‘yicha differensiallaymiz: f′(x) = 3x² − 3.",
                    ),
                    L(
                        "Приравниваем к нулю: 3(x² − 1) = 0, значит x = −1 или x = 1.",
                        "Set it to zero: 3(x² − 1) = 0, so x = −1 or x = 1.",
                        "Nolga tenglashtiramiz: 3(x² − 1) = 0, demak x = −1 yoki x = 1.",
                    ),
                    L(
                        "Вторая производная f″(x) = 6x. При x = −1 она отрицательна (максимум), при x = 1 положительна (минимум).",
                        "The second derivative is f″(x) = 6x. At x = −1 it is negative (maximum), at x = 1 it is positive (minimum).",
                        "Ikkinchi hosila f″(x) = 6x. x = −1 da u manfiy (maksimum), x = 1 da musbat (minimum).",
                    ),
                ],
                "answer": L(
                    "f′(x) = 3x² − 3; максимум в (−1, 2), минимум в (1, −2).",
                    "f′(x) = 3x² − 3; maximum at (−1, 2), minimum at (1, −2).",
                    "f′(x) = 3x² − 3; maksimum (−1, 2) da, minimum (1, −2) da.",
                ),
                "why": L(
                    "Знак второй производной показывает выпуклость. Если f″ < 0, график выгнут вниз и критическая точка — максимум; если f″ > 0 — минимум.",
                    "The sign of the second derivative shows concavity. If f″ < 0 the graph bends down and the critical point is a maximum; if f″ > 0 it is a minimum.",
                    "Ikkinchi hosila ishorasi qavariqlikni ko‘rsatadi. f″ < 0 bo‘lsa grafik pastga qavariq va kritik nuqta maksimum; f″ > 0 bo‘lsa minimum.",
                ),
            },
            {
                "title": L("Определённый интеграл", "A definite integral", "Aniq integral"),
                "problem": L(
                    "Вычислите ∫₀² (3x² + 2x) dx.",
                    "Compute ∫₀² (3x² + 2x) dx.",
                    "∫₀² (3x² + 2x) dx ni hisoblang.",
                ),
                "steps": [
                    L(
                        "Находим первообразную: F(x) = x³ + x².",
                        "Find an antiderivative: F(x) = x³ + x².",
                        "Boshlang‘ich funksiyani topamiz: F(x) = x³ + x².",
                    ),
                    L(
                        "Подставляем верхний и нижний пределы: F(2) = 8 + 4 = 12, F(0) = 0.",
                        "Substitute the upper and lower limits: F(2) = 8 + 4 = 12, F(0) = 0.",
                        "Yuqori va quyi chegaralarni qo‘yamiz: F(2) = 8 + 4 = 12, F(0) = 0.",
                    ),
                    L(
                        "По формуле Ньютона–Лейбница вычитаем: 12 − 0 = 12.",
                        "By the Newton–Leibniz formula subtract: 12 − 0 = 12.",
                        "Nyuton–Leybnits formulasi bo‘yicha ayiramiz: 12 − 0 = 12.",
                    ),
                ],
                "answer": L("∫₀² (3x² + 2x) dx = 12.", "∫₀² (3x² + 2x) dx = 12.", "∫₀² (3x² + 2x) dx = 12."),
                "why": L(
                    "Интеграл и производная — обратные операции. Мы нашли функцию, производная которой равна подынтегральному выражению, и оценили её на границах.",
                    "Integration and differentiation are inverse operations. We found a function whose derivative is the integrand and evaluated it at the boundaries.",
                    "Integrallash va differensiallash — teskari amallar. Biz hosilasi integral ostidagi ifodaga teng funksiyani topdik va uni chegaralarda hisobladik.",
                ),
            },
        ],
    },
    "regression": {
        "basics": [
            {
                "title": L("Что такое регрессия", "What regression is", "Regressiya nima"),
                "body": L(
                    "Регрессия ищет зависимость между величинами и строит модель для прогноза. Простая линейная регрессия подбирает прямую y = ax + b так, чтобы она проходила как можно ближе ко всем точкам.",
                    "Regression looks for a relationship between quantities and builds a model for prediction. Simple linear regression fits a line y = ax + b that stays as close as possible to all points.",
                    "Regressiya kattaliklar orasidagi bog‘lanishni qidiradi va prognoz uchun model tuzadi. Oddiy chiziqli regressiya barcha nuqtalarga imkon qadar yaqin o‘tadigan y = ax + b to‘g‘ri chizig‘ini tanlaydi.",
                ),
            },
            {
                "title": L("Остатки и качество модели", "Residuals and model quality", "Qoldiqlar va model sifati"),
                "body": L(
                    "Остаток — разница между реальным значением и прогнозом. Чем меньше остатки, тем лучше модель описывает данные. Коэффициент детерминации R² показывает долю разброса y, объяснённую моделью: R² = 1 — идеальное совпадение.",
                    "A residual is the difference between the actual value and the prediction. Smaller residuals mean a better fit. The coefficient of determination R² shows the share of the variation in y explained by the model: R² = 1 is a perfect fit.",
                    "Qoldiq — haqiqiy qiymat va prognoz orasidagi farq. Qoldiqlar qanchalik kichik bo‘lsa, model ma’lumotlarni shunchalik yaxshi tasvirlaydi. Determinatsiya koeffitsiyenti R² y ning model bilan izohlangan tarqoqligi ulushini ko‘rsatadi: R² = 1 — mukammal moslik.",
                ),
            },
        ],
        "examples": [
            {
                "title": L("Прямая наименьших квадратов", "Least-squares line", "Eng kichik kvadratlar chizig‘i"),
                "problem": L(
                    "По точкам (1, 2), (2, 3), (3, 5) постройте линейную регрессию.",
                    "Fit a linear regression to the points (1, 2), (2, 3), (3, 5).",
                    "(1, 2), (2, 3), (3, 5) nuqtalar uchun chiziqli regressiya tuzing.",
                ),
                "steps": [
                    L(
                        "Средние: x̄ = 2, ȳ = 10/3. Отклонения по x: −1, 0, 1.",
                        "Means: x̄ = 2, ȳ = 10/3. Deviations in x: −1, 0, 1.",
                        "O‘rtachalar: x̄ = 2, ȳ = 10/3. x bo‘yicha chetlanishlar: −1, 0, 1.",
                    ),
                    L(
                        "Sxx = 1 + 0 + 1 = 2; Sxy = (−1)(2 − 10/3) + 0 + 1(5 − 10/3) = 3.",
                        "Sxx = 1 + 0 + 1 = 2; Sxy = (−1)(2 − 10/3) + 0 + 1(5 − 10/3) = 3.",
                        "Sxx = 1 + 0 + 1 = 2; Sxy = (−1)(2 − 10/3) + 0 + 1(5 − 10/3) = 3.",
                    ),
                    L(
                        "Наклон a = Sxy/Sxx = 1.5, свободный член b = ȳ − a·x̄ = 10/3 − 3 = 1/3.",
                        "Slope a = Sxy/Sxx = 1.5, intercept b = ȳ − a·x̄ = 10/3 − 3 = 1/3.",
                        "Nishablik a = Sxy/Sxx = 1.5, ozod had b = ȳ − a·x̄ = 10/3 − 3 = 1/3.",
                    ),
                ],
                "answer": L("y = 1.5x + 1/3.", "y = 1.5x + 1/3.", "y = 1.5x + 1/3."),
                "why": L(
                    "Метод наименьших квадратов минимизирует сумму квадратов остатков. Квадраты удобны: они не дают положительным и отрицательным ошибкам взаимно уничтожиться.",
                    "Least squares minimises the sum of squared residuals. Squares are convenient: they prevent positive and negative errors from cancelling out.",
                    "Eng kichik kvadratlar usuli qoldiqlar kvadratlari yig‘indisini minimallashtiradi. Kvadratlar qulay: ular musbat va manfiy xatolarning o‘zaro yo‘qolishiga yo‘l qo‘ymaydi.",
                ),
            },
            {
                "title": L("Как читать R² и наклон", "Reading R² and slope", "R² va nishablikni o‘qish"),
                "problem": L(
                    "Модель дала y = 2.1x + 4 и R² = 0.94. Что это значит?",
                    "A model gives y = 2.1x + 4 and R² = 0.94. What does it mean?",
                    "Model y = 2.1x + 4 va R² = 0.94 berdi. Bu nimani bildiradi?",
                ),
                "steps": [
                    L(
                        "R² = 0.94 означает, что модель объясняет 94% разброса y.",
                        "R² = 0.94 means the model explains 94% of the variation in y.",
                        "R² = 0.94 model y tarqoqligining 94% ini izohlashini bildiradi.",
                    ),
                    L(
                        "Наклон 2.1: при увеличении x на 1 единицу прогноз y растёт в среднем на 2.1.",
                        "Slope 2.1: increasing x by 1 raises the predicted y by 2.1 on average.",
                        "Nishablik 2.1: x ni 1 birlikka oshirish prognoz y ni o‘rtacha 2.1 ga oshiradi.",
                    ),
                    L(
                        "Свободный член 4 — прогноз при x = 0, но он имеет смысл только если x = 0 достижим.",
                        "The intercept 4 is the prediction at x = 0, but it only makes sense if x = 0 is attainable.",
                        "Ozod had 4 — x = 0 dagi prognoz, ammo u faqat x = 0 ga erishish mumkin bo‘lsa mantiqiy.",
                    ),
                ],
                "answer": L(
                    "Сильная линейная связь; рост x на 1 даёт в среднем +2.1 к y.",
                    "A strong linear relationship; a 1-unit increase in x gives about +2.1 in y.",
                    "Kuchli chiziqli bog‘lanish; x ni 1 ga oshirish y ni o‘rtacha +2.1 ga oshiradi.",
                ),
                "why": L(
                    "R² не доказывает причинность и не гарантирует точный прогноз за пределами данных. Всегда смотрите на график остатков и диапазон x.",
                    "R² does not prove causation or guarantee accurate predictions outside the data. Always inspect the residual plot and the range of x.",
                    "R² sabab-oqibatni isbotlamaydi va ma’lumotlardan tashqarida aniq prognozni kafolatlamaydi. Har doim qoldiqlar grafigi va x oralig‘iga qarang.",
                ),
            },
        ],
    },
    "geometry": {
        "basics": [
            {
                "title": L("Вектор — это направление и длина", "A vector is direction and length", "Vektor — yo‘nalish va uzunlik"),
                "body": L(
                    "Вектор задаётся координатами и описывает сдвиг: из точки A в точку B. Его длина |u| = √(x² + y² + z²). Векторы можно складывать, вычитать и умножать на число — получаются новые векторы.",
                    "A vector is given by coordinates and describes a shift: from point A to point B. Its length is |u| = √(x² + y² + z²). Vectors can be added, subtracted and scaled — the results are new vectors.",
                    "Vektor koordinatalar bilan beriladi va siljishni tasvirlaydi: A nuqtadan B nuqtaga. Uning uzunligi |u| = √(x² + y² + z²). Vektorlarni qo‘shish, ayirish va songa ko‘paytirish mumkin — natijada yangi vektorlar hosil bo‘ladi.",
                ),
            },
            {
                "title": L("Скалярное и векторное произведение", "Dot and cross product", "Skalyar va vektor ko‘paytma"),
                "body": L(
                    "Скалярное произведение u·v = |u||v|cos θ даёт число и помогает найти угол и проекцию. Векторное произведение u×v даёт вектор, перпендикулярный обоим, а его длина равна площади параллелограмма.",
                    "The dot product u·v = |u||v|cos θ gives a number and helps find angles and projections. The cross product u×v gives a vector perpendicular to both, and its length equals the area of the parallelogram.",
                    "Skalyar ko‘paytma u·v = |u||v|cos θ son beradi va burchak hamda proyeksiyani topishga yordam beradi. Vektor ko‘paytma u×v ikkalasiga perpendikulyar vektor beradi, uning uzunligi parallelogramm yuzasiga teng.",
                ),
            },
        ],
        "examples": [
            {
                "title": L("Угол между векторами", "Angle between vectors", "Vektorlar orasidagi burchak"),
                "problem": L(
                    "Найдите угол между u = (3, 4) и v = (1, 2).",
                    "Find the angle between u = (3, 4) and v = (1, 2).",
                    "u = (3, 4) va v = (1, 2) vektorlar orasidagi burchakni toping.",
                ),
                "steps": [
                    L(
                        "Длины: |u| = √(9 + 16) = 5, |v| = √(1 + 4) = √5.",
                        "Lengths: |u| = √(9 + 16) = 5, |v| = √(1 + 4) = √5.",
                        "Uzunliklar: |u| = √(9 + 16) = 5, |v| = √(1 + 4) = √5.",
                    ),
                    L(
                        "Скалярное произведение: u·v = 3·1 + 4·2 = 11.",
                        "Dot product: u·v = 3·1 + 4·2 = 11.",
                        "Skalyar ko‘paytma: u·v = 3·1 + 4·2 = 11.",
                    ),
                    L(
                        "cos θ = 11/(5√5) ≈ 0.984, значит θ ≈ 10.3°.",
                        "cos θ = 11/(5√5) ≈ 0.984, so θ ≈ 10.3°.",
                        "cos θ = 11/(5√5) ≈ 0.984, demak θ ≈ 10.3°.",
                    ),
                ],
                "answer": L("θ ≈ 10.3°.", "θ ≈ 10.3°.", "θ ≈ 10.3°."),
                "why": L(
                    "Скалярное произведение измеряет, насколько векторы смотрят в одну сторону. Для перпендикулярных векторов оно равно нулю, для сонаправленных максимально.",
                    "The dot product measures how much two vectors point the same way. It is zero for perpendicular vectors and maximal for parallel ones.",
                    "Skalyar ko‘paytma vektorlar qanchalik bir tomonga qarashini o‘lchaydi. Perpendikulyar vektorlar uchun u nolga, bir yo‘nalishdagilar uchun maksimalga teng.",
                ),
            },
            {
                "title": L("Треугольник 3–4–5", "The 3–4–5 triangle", "3–4–5 uchburchagi"),
                "problem": L(
                    "Стороны треугольника равны 3, 4 и 5. Найдите площадь, периметр и радиусы окружностей.",
                    "A triangle has sides 3, 4 and 5. Find its area, perimeter and circle radii.",
                    "Uchburchak tomonlari 3, 4 va 5. Yuza, perimetr va aylana radiuslarini toping.",
                ),
                "steps": [
                    L(
                        "Проверяем теорему Пифагора: 3² + 4² = 9 + 16 = 25 = 5², значит треугольник прямоугольный.",
                        "Check Pythagoras: 3² + 4² = 9 + 16 = 25 = 5², so the triangle is right-angled.",
                        "Pifagor teoremasini tekshiramiz: 3² + 4² = 9 + 16 = 25 = 5², demak uchburchak to‘g‘ri burchakli.",
                    ),
                    L(
                        "Площадь: половина произведения катетов, S = 3·4/2 = 6. Периметр: 3 + 4 + 5 = 12.",
                        "Area: half the product of the legs, S = 3·4/2 = 6. Perimeter: 3 + 4 + 5 = 12.",
                        "Yuza: katetlar ko‘paytmasining yarmi, S = 3·4/2 = 6. Perimetr: 3 + 4 + 5 = 12.",
                    ),
                    L(
                        "Радиус описанной окружности R = c/2 = 2.5; вписанной r = S/p = 6/6 = 1, где p — полупериметр.",
                        "Circumradius R = c/2 = 2.5; inradius r = S/p = 6/6 = 1, where p is the semiperimeter.",
                        "Tashqi aylana radiusi R = c/2 = 2.5; ichki aylana r = S/p = 6/6 = 1, bunda p — yarim perimetr.",
                    ),
                ],
                "answer": L("S = 6, P = 12, R = 2.5, r = 1.", "S = 6, P = 12, R = 2.5, r = 1.", "S = 6, P = 12, R = 2.5, r = 1."),
                "why": L(
                    "В прямоугольном треугольнике гипотенуза — диаметр описанной окружности. Площадь через полупериметр r = S/p работает для любого треугольника.",
                    "In a right triangle the hypotenuse is the diameter of the circumcircle. The formula r = S/p works for any triangle.",
                    "To‘g‘ri burchakli uchburchakda gipotenuza tashqi aylana diametridir. r = S/p formulasi ixtiyoriy uchburchak uchun ishlaydi.",
                ),
            },
        ],
    },
    "probability": {
        "basics": [
            {
                "title": L("Вероятность — это доля", "Probability is a share", "Ehtimollik — bu ulush"),
                "body": L(
                    "Вероятность события — число от 0 до 1. Если все исходы равновозможны, P(A) = число благоприятных исходов / общее число исходов. Сумма вероятностей события и противоположного равна 1.",
                    "The probability of an event is a number from 0 to 1. If all outcomes are equally likely, P(A) = favourable outcomes / total outcomes. The probabilities of an event and its complement add up to 1.",
                    "Hodisa ehtimolligi 0 dan 1 gacha son. Agar barcha natijalar teng imkoniyatli bo‘lsa, P(A) = qulay natijalar soni / umumiy natijalar soni. Hodisa va unga qarama-qarshi hodisa ehtimolliklari yig‘indisi 1 ga teng.",
                ),
            },
            {
                "title": L("Среднее и разброс", "Mean and spread", "O‘rtacha va tarqoqlik"),
                "body": L(
                    "Среднее описывает центр данных, а дисперсия и стандартное отклонение — насколько сильно значения отличаются от среднего. Большое стандартное отклонение означает более «разбросанные» данные.",
                    "The mean describes the centre of the data, while variance and standard deviation describe how far values spread around it. A large standard deviation means more scattered data.",
                    "O‘rtacha ma’lumotlar markazini, dispersiya va standart chetlanish esa qiymatlar undan qanchalik uzoqlashishini tasvirlaydi. Katta standart chetlanish ma’lumotlar ko‘proq tarqoq ekanini bildiradi.",
                ),
            },
        ],
        "examples": [
            {
                "title": L("Два кубика", "Two dice", "Ikki kubik"),
                "problem": L(
                    "Бросают два кубика. Найдите вероятность суммы 7 и вероятность хотя бы одной шестёрки.",
                    "Two dice are rolled. Find the probability of a sum of 7 and of at least one six.",
                    "Ikki kubik tashlanadi. Yig‘indi 7 bo‘lish ehtimolini va kamida bitta oltilik tushish ehtimolini toping.",
                ),
                "steps": [
                    L(
                        "Всего равновозможных исходов 6·6 = 36.",
                        "There are 6·6 = 36 equally likely outcomes.",
                        "Jami teng imkoniyatli natijalar 6·6 = 36.",
                    ),
                    L(
                        "Сумма 7: пары (1,6), (2,5), (3,4), (4,3), (5,2), (6,1) — 6 исходов, P = 6/36 = 1/6.",
                        "Sum 7: pairs (1,6), (2,5), (3,4), (4,3), (5,2), (6,1) — 6 outcomes, P = 6/36 = 1/6.",
                        "Yig‘indi 7: (1,6), (2,5), (3,4), (4,3), (5,2), (6,1) juftlari — 6 natija, P = 6/36 = 1/6.",
                    ),
                    L(
                        "Хотя бы одна шестёрка: проще через противоположное событие. Ни одной шестёрки — 5·5 = 25 исходов, значит P = 1 − 25/36 = 11/36.",
                        "At least one six: use the complement. No six at all — 5·5 = 25 outcomes, so P = 1 − 25/36 = 11/36.",
                        "Kamida bitta oltilik: qarama-qarshi hodisa orqali osonroq. Birorta oltilik yo‘q — 5·5 = 25 natija, demak P = 1 − 25/36 = 11/36.",
                    ),
                ],
                "answer": L("P(сумма 7) = 1/6; P(хотя бы одна 6) = 11/36.", "P(sum 7) = 1/6; P(at least one 6) = 11/36.", "P(yig‘indi 7) = 1/6; P(kamida bitta 6) = 11/36."),
                "why": L(
                    "Исходы кубиков независимы, поэтому общее число исходов перемножается. Приём «через противоположное событие» часто короче прямого подсчёта.",
                    "Dice outcomes are independent, so the total number of outcomes multiplies. The complement trick is often shorter than direct counting.",
                    "Kubik natijalari erkli, shuning uchun umumiy natijalar soni ko‘paytiriladi. Qarama-qarshi hodisa usuli ko‘pincha to‘g‘ridan-to‘g‘ri sanashdan qisqaroq.",
                ),
            },
            {
                "title": L("Биномиальное распределение", "Binomial distribution", "Binom taqsimot"),
                "problem": L(
                    "Вероятность успеха p = 0.3, проводится n = 10 независимых испытаний. Найдите P(X = 3).",
                    "The success probability is p = 0.3 in n = 10 independent trials. Find P(X = 3).",
                    "Muvaffaqiyat ehtimoli p = 0.3, n = 10 ta erkli sinov. P(X = 3) ni toping.",
                ),
                "steps": [
                    L(
                        "Число способов выбрать 3 успеха из 10: C(10, 3) = 120.",
                        "The number of ways to choose 3 successes out of 10: C(10, 3) = 120.",
                        "10 tadan 3 ta muvaffaqiyatni tanlash usullari soni: C(10, 3) = 120.",
                    ),
                    L(
                        "Вероятность одной конкретной комбинации: 0.3³ · 0.7⁷.",
                        "The probability of one specific combination: 0.3³ · 0.7⁷.",
                        "Bitta aniq kombinatsiya ehtimoli: 0.3³ · 0.7⁷.",
                    ),
                    L(
                        "Умножаем: 120 · 0.027 · 0.0823543 ≈ 0.2668.",
                        "Multiply: 120 · 0.027 · 0.0823543 ≈ 0.2668.",
                        "Ko‘paytiramiz: 120 · 0.027 · 0.0823543 ≈ 0.2668.",
                    ),
                ],
                "answer": L("P(X = 3) ≈ 0.267.", "P(X = 3) ≈ 0.267.", "P(X = 3) ≈ 0.267."),
                "why": L(
                    "Формула Бернулли складывает вероятности всех комбинаций с тремя успехами. Испытания независимы, поэтому вероятности перемножаются.",
                    "The Bernoulli formula adds the probabilities of all combinations with three successes. Trials are independent, so probabilities multiply.",
                    "Bernulli formulasi uchta muvaffaqiyatli barcha kombinatsiyalar ehtimolliklarini qo‘shadi. Sinovlar erkli, shuning uchun ehtimolliklar ko‘paytiriladi.",
                ),
            },
        ],
    },
    "numerical-methods": {
        "basics": [
            {
                "title": L("Зачем нужны численные методы", "Why numerical methods", "Nima uchun raqamli usullar kerak"),
                "body": L(
                    "Многие уравнения нельзя решить точной формулой. Численные методы находят приближённое решение за конечное число шагов и позволяют контролировать точность. Чем меньше допуск, тем больше шагов обычно требуется.",
                    "Many equations have no exact closed-form solution. Numerical methods find an approximate solution in a finite number of steps and let you control accuracy. A smaller tolerance usually requires more steps.",
                    "Ko‘p tenglamalarni aniq formula bilan yechib bo‘lmaydi. Raqamli usullar chekli qadamda taqribiy yechim topadi va aniqlikni nazorat qilish imkonini beradi. Kichikroq tolerantlik odatda ko‘proq qadam talab qiladi.",
                ),
            },
            {
                "title": L("Итерации и сходимость", "Iterations and convergence", "Iteratsiyalar va yaqinlashuv"),
                "body": L(
                    "Итерационный метод начинает с начального приближения и последовательно его уточняет. Если значения приближаются к одному числу, метод сходится. Важно проверять условие остановки: |xₙ₊₁ − xₙ| < ε.",
                    "An iterative method starts from an initial guess and refines it step by step. If the values approach a single number, the method converges. Always check the stopping rule: |xₙ₊₁ − xₙ| < ε.",
                    "Iteratsion usul boshlang‘ich yaqinlashuvdan boshlanadi va uni bosqichma-bosqich aniqlashtiradi. Qiymatlar bitta songa yaqinlashsa, usul yaqinlashadi. To‘xtash shartini tekshirish muhim: |xₙ₊₁ − xₙ| < ε.",
                ),
            },
        ],
        "examples": [
            {
                "title": L("Метод бисекции", "Bisection method", "Biseksiya usuli"),
                "problem": L(
                    "Найдите корень x² − 2 = 0 на отрезке [1, 2] методом бисекции за 3 шага.",
                    "Find a root of x² − 2 = 0 on [1, 2] with three bisection steps.",
                    "[1, 2] oraliqda x² − 2 = 0 ildizini biseksiya usuli bilan 3 qadamda toping.",
                ),
                "steps": [
                    L(
                        "f(1) = −1 < 0, f(2) = 2 > 0 — на концах разные знаки, корень внутри.",
                        "f(1) = −1 < 0, f(2) = 2 > 0 — the signs differ, so a root lies inside.",
                        "f(1) = −1 < 0, f(2) = 2 > 0 — uchlarida ishoralar farq qiladi, demak ildiz ichkarida.",
                    ),
                    L(
                        "Середина 1.5: f(1.5) = 0.25 > 0, значит корень в [1, 1.5].",
                        "Midpoint 1.5: f(1.5) = 0.25 > 0, so the root is in [1, 1.5].",
                        "O‘rta nuqta 1.5: f(1.5) = 0.25 > 0, demak ildiz [1, 1.5] da.",
                    ),
                    L(
                        "Середина 1.25: f(1.25) = −0.4375 < 0 → [1.25, 1.5]. Середина 1.375: f ≈ −0.109 < 0 → [1.375, 1.5]. Приближение ≈ 1.44.",
                        "Midpoint 1.25: f(1.25) = −0.4375 < 0 → [1.25, 1.5]. Midpoint 1.375: f ≈ −0.109 < 0 → [1.375, 1.5]. Approximation ≈ 1.44.",
                        "O‘rta nuqta 1.25: f(1.25) = −0.4375 < 0 → [1.25, 1.5]. O‘rta nuqta 1.375: f ≈ −0.109 < 0 → [1.375, 1.5]. Taqribiy qiymat ≈ 1.44.",
                    ),
                ],
                "answer": L("Корень ≈ 1.414; после 3 шагов отрезок [1.375, 1.5].", "Root ≈ 1.414; after 3 steps the interval is [1.375, 1.5].", "Ildiz ≈ 1.414; 3 qadamdan so‘ng oraliq [1.375, 1.5]."),
                "why": L(
                    "Бисекция всегда сходится, если функция непрерывна и на концах разные знаки. Каждый шаг уменьшает длину отрезка вдвое, но сходимость медленная.",
                    "Bisection always converges if the function is continuous and the endpoints have opposite signs. Each step halves the interval, but convergence is slow.",
                    "Agar funksiya uzluksiz va uchlarida ishoralar farq qilsa, biseksiya doim yaqinlashadi. Har qadam oraliqni ikki baravar kamaytiradi, ammo yaqinlashuv sekin.",
                ),
            },
            {
                "title": L("Метод Ньютона", "Newton's method", "Nyuton usuli"),
                "problem": L(
                    "Решите x² − 2 = 0 методом Ньютона, начиная с x₀ = 1.5.",
                    "Solve x² − 2 = 0 by Newton's method starting from x₀ = 1.5.",
                    "x² − 2 = 0 ni Nyuton usuli bilan x₀ = 1.5 dan boshlab yeching.",
                ),
                "steps": [
                    L(
                        "f(x) = x² − 2, f′(x) = 2x. Формула: xₙ₊₁ = xₙ − (xₙ² − 2)/(2xₙ).",
                        "f(x) = x² − 2, f′(x) = 2x. Formula: xₙ₊₁ = xₙ − (xₙ² − 2)/(2xₙ).",
                        "f(x) = x² − 2, f′(x) = 2x. Formula: xₙ₊₁ = xₙ − (xₙ² − 2)/(2xₙ).",
                    ),
                    L(
                        "Первый шаг: x₁ = 1.5 − (0.25)/(3) ≈ 1.4167.",
                        "First step: x₁ = 1.5 − (0.25)/(3) ≈ 1.4167.",
                        "Birinchi qadam: x₁ = 1.5 − (0.25)/(3) ≈ 1.4167.",
                    ),
                    L(
                        "Второй шаг: x₂ ≈ 1.41422 — уже почти точный корень √2 ≈ 1.41421.",
                        "Second step: x₂ ≈ 1.41422 — already almost the exact root √2 ≈ 1.41421.",
                        "Ikkinchi qadam: x₂ ≈ 1.41422 — allaqachon aniq ildiz √2 ≈ 1.41421 ga juda yaqin.",
                    ),
                ],
                "answer": L("√2 ≈ 1.41421; двух шагов достаточно для 5 знаков.", "√2 ≈ 1.41421; two steps give five correct digits.", "√2 ≈ 1.41421; 5 ta raqam uchun ikki qadam yetarli."),
                "why": L(
                    "Ньютон заменяет кривую касательной и прыгает в точку её пересечения с осью. Вблизи корня метод сходится очень быстро, но может уйти в сторону при плохом начальном приближении.",
                    "Newton replaces the curve with its tangent and jumps to where it crosses the axis. Near a root it converges very fast, but a poor initial guess can send it off course.",
                    "Nyuton egri chiziqni urinma bilan almashtiradi va uning o‘q bilan kesishgan nuqtasiga o‘tadi. Ildiz yaqinida usul juda tez yaqinlashadi, ammo yomon boshlang‘ich taxmin uni chetga olib ketishi mumkin.",
                ),
            },
        ],
    },
}

# Дополнительные материалы, которые расширяют существующие разделы.
EXTRA_THEORY = {
    "linear-algebra": [
        {
            "title": L("Почему метод Гаусса работает", "Why Gaussian elimination works", "Gauss usuli nima uchun ishlaydi"),
            "body": L(
                "Элементарные преобразования строк — перестановка, умножение на ненулевое число и прибавление кратной строки — не меняют множество решений. Поэтому вместо исходной системы можно решать более простую ступенчатую, а затем вернуться назад подстановкой.",
                "Elementary row operations — swapping rows, multiplying by a nonzero number and adding a multiple of a row — do not change the solution set. Instead of the original system we can solve a simpler echelon form and then back-substitute.",
                "Satrlarning elementar almashtirishlari — satrlarni almashtirish, nolmas songa ko‘paytirish va satrga karrali qo‘shish — yechimlar to‘plamini o‘zgartirmaydi. Shuning uchun dastlabki sistema o‘rniga oddiyroq pog‘onali ko‘rinishni yechib, keyin teskari qo‘yish mumkin.",
            ),
        },
    ],
    "calculus": [
        {
            "title": L("Производная и интеграл — обратные операции", "Derivative and integral are inverses", "Hosila va integral — teskari amallar"),
            "body": L(
                "Если F′(x) = f(x), то F называется первообразной f. Определённый интеграл накапливает мгновенные изменения: если f — скорость, то интеграл — пройденный путь. Эта связь называется основной теоремой анализа.",
                "If F′(x) = f(x), then F is an antiderivative of f. A definite integral accumulates instantaneous changes: if f is velocity, the integral is distance travelled. This link is the fundamental theorem of calculus.",
                "Agar F′(x) = f(x) bo‘lsa, F f ning boshlang‘ich funksiyasi deyiladi. Aniq integral oniy o‘zgarishlarni to‘playdi: f tezlik bo‘lsa, integral bosib o‘tilgan yo‘ldir. Bu bog‘lanish analizning asosiy teoremasi deyiladi.",
            ),
        },
    ],
    "regression": [
        {
            "title": L("Почему квадраты, а не модули", "Why squares, not absolute values", "Nega kvadratlar, modullar emas"),
            "body": L(
                "Сумма квадратов остатков удобна: она дифференцируема, и её минимум находится из линейных уравнений. Квадраты сильнее штрафуют большие ошибки, поэтому модель чувствительна к выбросам — это стоит проверять на графике.",
                "The sum of squared residuals is convenient: it is differentiable and its minimum comes from linear equations. Squares penalise large errors more strongly, so the model is sensitive to outliers — check this on a plot.",
                "Qoldiqlar kvadratlari yig‘indisi qulay: u differensiallanuvchi va uning minimumi chiziqli tenglamalardan topiladi. Kvadratlar katta xatolarni kuchliroq jazolaydi, shuning uchun model chetki qiymatlarga sezgir — buni grafikda tekshiring.",
            ),
        },
    ],
    "geometry": [
        {
            "title": L("Почему u·v = |u||v|cos θ", "Why u·v = |u||v|cos θ", "Nega u·v = |u||v|cos θ"),
            "body": L(
                "По теореме косинусов для треугольника, построенного на u и v, получаем |u − v|² = |u|² + |v|² − 2|u||v|cos θ. Раскрывая левую часть через координаты, приходим к u·v = |u||v|cos θ. Отсюда сразу следуют формула угла и условие перпендикулярности.",
                "The law of cosines for the triangle built on u and v gives |u − v|² = |u|² + |v|² − 2|u||v|cos θ. Expanding the left side in coordinates yields u·v = |u||v|cos θ. The angle formula and the perpendicularity test follow immediately.",
                "u va v ustida qurilgan uchburchak uchun kosinuslar teoremasi |u − v|² = |u|² + |v|² − 2|u||v|cos θ ni beradi. Chap tomonni koordinatalar orqali ochib, u·v = |u||v|cos θ ga kelamiz. Bundan burchak formulasi va perpendikulyarlik sharti bevosita kelib chiqadi.",
            ),
        },
    ],
    "probability": [
        {
            "title": L("Условная вероятность и Байес", "Conditional probability and Bayes", "Shartli ehtimollik va Bayes"),
            "body": L(
                "Условная вероятность P(A|B) — вероятность A при известном B. Формула Байеса переворачивает условие: P(A|B) = P(B|A)P(A)/P(B). Она особенно полезна в диагностике, когда известна чувствительность теста, но нужна вероятность болезни после положительного результата.",
                "Conditional probability P(A|B) is the probability of A given B. Bayes' formula reverses the condition: P(A|B) = P(B|A)P(A)/P(B). It is especially useful in diagnostics, where the test sensitivity is known but the probability of disease after a positive result is needed.",
                "Shartli ehtimollik P(A|B) — B ma’lum bo‘lganda A ehtimoli. Bayes formulasi shartni teskari aylantiradi: P(A|B) = P(B|A)P(A)/P(B). U ayniqsa diagnostikada foydali: test sezgirligi ma’lum, ammo musbat natijadan keyin kasallik ehtimoli kerak bo‘ladi.",
            ),
        },
    ],
    "numerical-methods": [
        {
            "title": L("Порядок сходимости", "Order of convergence", "Yaqinlashuv tartibi"),
            "body": L(
                "Метод бисекции уменьшает ошибку примерно вдвое за шаг — это линейная сходимость. Метод Ньютона вблизи корня удваивает число верных знаков — квадратичная сходимость. Поэтому Ньютон быстрее, но требует хорошей начальной точки и ненулевой производной.",
                "Bisection roughly halves the error each step — linear convergence. Near a root Newton doubles the number of correct digits — quadratic convergence. Newton is faster but needs a good starting point and a nonzero derivative.",
                "Biseksiya har qadamda xatoni taxminan ikki baravar kamaytiradi — chiziqli yaqinlashuv. Nyuton ildiz yaqinida to‘g‘ri raqamlar sonini ikki baravar oshiradi — kvadratik yaqinlashuv. Shuning uchun Nyuton tezroq, ammo yaxshi boshlang‘ich nuqta va nolmas hosila talab qiladi.",
            ),
        },
    ],
}

EXTRA_CONCEPTS = {
    "linear-algebra": [
        {"term": L("Линейная независимость", "Linear independence", "Chiziqli erkliik"), "desc": L(
            "Набор векторов независим, если ни один из них нельзя выразить через остальные. Именно независимые строки образуют базис образа матрицы.",
            "A set of vectors is independent if none of them can be expressed through the others. Independent rows form a basis of the matrix image.",
            "Vektorlar to‘plami, agar ularning birortasini qolganlari orqali ifodalab bo‘lmasa, chiziqli erkli bo‘ladi. Aynan erkli satrlar matritsa obrazining bazisini tashkil qiladi.",
        )},
        {"term": L("LU-разложение", "LU decomposition", "LU yoyilma"), "desc": L(
            "Представление A = LU, где L — нижнетреугольная, U — верхнетреугольная. Ускоряет решение многих систем с одной и той же матрицей A.",
            "A factorisation A = LU with L lower triangular and U upper triangular. It speeds up solving many systems with the same matrix A.",
            "A = LU yoyilma, bunda L quyi uchburchak, U yuqori uchburchak. Bir xil A matritsali ko‘p sistemalarni yechishni tezlashtiradi.",
        )},
    ],
    "calculus": [
        {"term": L("Непрерывность", "Continuity", "Uzluksizlik"), "desc": L(
            "Функция непрерывна в точке, если её предел совпадает со значением. Непрерывность нужна для теорем о промежуточном значении и для многих численных методов.",
            "A function is continuous at a point if its limit equals its value. Continuity is required for the intermediate value theorem and many numerical methods.",
            "Funksiya nuqtada uzluksiz bo‘ladi, agar uning limiti qiymatiga teng bo‘lsa. Uzluksizlik oraliq qiymat teoremasi va ko‘p raqamli usullar uchun zarur.",
        )},
        {"term": L("Асимптота", "Asymptote", "Asimptota"), "desc": L(
            "Прямая, к которой график приближается, но не обязан её касаться. Вертикальные асимптоты ищут там, где функция уходит в бесконечность.",
            "A line that a graph approaches without necessarily touching. Vertical asymptotes occur where the function tends to infinity.",
            "Grafik yaqinlashadigan, ammo tegishi shart bo‘lmagan to‘g‘ri chiziq. Vertikal asimptotalar funksiya cheksizlikka intiladigan joyda bo‘ladi.",
        )},
    ],
    "regression": [
        {"term": L("Корреляция", "Correlation", "Korrelyatsiya"), "desc": L(
            "Число от −1 до 1, показывающее силу линейной связи. Корреляция не означает причинности: обе величины могут зависеть от третьего фактора.",
            "A number from −1 to 1 showing the strength of a linear relationship. Correlation does not imply causation: both quantities may depend on a third factor.",
            "−1 dan 1 gacha son chiziqli bog‘lanish kuchini ko‘rsatadi. Korrelyatsiya sabab-oqibatni bildirmaydi: ikkala kattalik uchinchi omilga bog‘liq bo‘lishi mumkin.",
        )},
        {"term": L("Переобучение", "Overfitting", "Ortiqcha o‘rganish"), "desc": L(
            "Модель слишком точно подстроилась под обучающие данные и плохо работает на новых. Полином высокой степени часто переобучается.",
            "A model fits the training data too closely and performs poorly on new data. High-degree polynomials often overfit.",
            "Model o‘quv ma’lumotlariga haddan tashqari moslashib, yangi ma’lumotlarda yomon ishlaydi. Yuqori darajali ko‘phadlar ko‘pincha ortiqcha o‘rganadi.",
        )},
    ],
    "geometry": [
        {"term": L("Ортогональность", "Orthogonality", "Ortogonallik"), "desc": L(
            "Векторы ортогональны, если их скалярное произведение равно нулю. Это удобный тест перпендикулярности без построения угла.",
            "Vectors are orthogonal when their dot product is zero. This is a convenient perpendicularity test without constructing the angle.",
            "Vektorlar skalyar ko‘paytmasi nolga teng bo‘lsa ortogonal bo‘ladi. Bu burchakni qurmasdan perpendikulyarlikni tekshirishning qulay usuli.",
        )},
        {"term": L("Нормаль плоскости", "Plane normal", "Tekislik normali"), "desc": L(
            "Вектор, перпендикулярный плоскости. Если известны точка и нормаль, уравнение плоскости записывается через скалярное произведение.",
            "A vector perpendicular to a plane. Given a point and the normal, the plane equation is written using the dot product.",
            "Tekislikka perpendikulyar vektor. Nuqta va normal ma’lum bo‘lsa, tekislik tenglamasi skalyar ko‘paytma orqali yoziladi.",
        )},
    ],
    "probability": [
        {"term": L("Независимость", "Independence", "Erklilik"), "desc": L(
            "События независимы, если P(A∩B) = P(A)P(B). Тогда наступление одного не меняет вероятность другого.",
            "Events are independent if P(A∩B) = P(A)P(B). Then one event does not change the probability of the other.",
            "Hodisalar P(A∩B) = P(A)P(B) bo‘lsa erkli bo‘ladi. U holda birining ro‘y berishi ikkinchisining ehtimolini o‘zgartirmaydi.",
        )},
        {"term": L("Математическое ожидание", "Expected value", "Matematik kutilma"), "desc": L(
            "Среднее значение случайной величины с учётом вероятностей. Для дискретной величины E[X] = Σ xᵢP(X = xᵢ).",
            "The probability-weighted average of a random variable. For a discrete variable E[X] = Σ xᵢP(X = xᵢ).",
            "Tasodifiy miqdorning ehtimolliklar bilan o‘lchangan o‘rtachasi. Diskret miqdor uchun E[X] = Σ xᵢP(X = xᵢ).",
        )},
    ],
    "numerical-methods": [
        {"term": L("Устойчивость", "Stability", "Barqarorlik"), "desc": L(
            "Свойство метода не усиливать маленькие ошибки. Неустойчивый алгоритм может дать совершенно неверный результат даже при хорошей формуле.",
            "The property of a method not to amplify small errors. An unstable algorithm can give a completely wrong result even with a good formula.",
            "Usulning kichik xatolarni kuchaytirmaslik xossasi. Barqaror bo‘lmagan algoritm yaxshi formula bilan ham butunlay noto‘g‘ri natija berishi mumkin.",
        )},
        {"term": L("Ошибка округления", "Rounding error", "Yaxlitlash xatosi"), "desc": L(
            "Компьютер хранит числа с конечной точностью. При вычитании близких чисел относительная ошибка может резко возрасти.",
            "A computer stores numbers with finite precision. Subtracting nearly equal numbers can sharply increase the relative error.",
            "Kompyuter sonlarni chekli aniqlikda saqlaydi. Yaqin sonlarni ayirishda nisbiy xatolik keskin oshishi mumkin.",
        )},
    ],
}

EXTRA_FORMULAS = {
    "linear-algebra": [
        {"name": L("Умножение матриц", "Matrix multiplication", "Matritsalarni ko‘paytirish"), "expr": "(AB)ᵢⱼ = Σₖ aᵢₖ bₖⱼ", "note": L(
            "Строка i матрицы A умножается на столбец j матрицы B. Число столбцов A должно равняться числу строк B.",
            "Row i of A is multiplied by column j of B. The number of columns of A must equal the number of rows of B.",
            "A ning i-satrи B ning j-ustuniga ko‘paytiriladi. A ustunlari soni B satrlari soniga teng bo‘lishi kerak.",
        )},
        {"name": L("След матрицы", "Matrix trace", "Matritsa izi"), "expr": "tr A = a₁₁ + a₂₂ + … + aₙₙ", "note": L(
            "След равен сумме собственных значений и не меняется при транспонировании.",
            "The trace equals the sum of eigenvalues and is invariant under transposition.",
            "Iz xos qiymatlar yig‘indisiga teng va transponirlashda o‘zgarmaydi.",
        )},
    ],
    "calculus": [
        {"name": L("Цепное правило", "Chain rule", "Zanjir qoidasi"), "expr": "(f(g(x)))′ = f′(g(x)) · g′(x)", "note": L(
            "Производная сложной функции — произведение внешней и внутренней производных.",
            "The derivative of a composition is the product of the outer and inner derivatives.",
            "Murakkab funksiya hosilasi tashqi va ichki hosilalarning ko‘paytmasidir.",
        )},
        {"name": L("Интегрирование по частям", "Integration by parts", "Bo‘laklab integrallash"), "expr": "∫ u dv = uv − ∫ v du", "note": L(
            "Помогает, когда подынтегральное выражение — произведение функции и производной другой.",
            "Useful when the integrand is a product of a function and the derivative of another.",
            "Integral ostidagi ifoda funksiya va boshqa funksiya hosilasining ko‘paytmasi bo‘lganda yordam beradi.",
        )},
    ],
    "regression": [
        {"name": L("МНК для прямой", "Least-squares line", "Chiziq uchun EKK"), "expr": "a = Sxy / Sxx,  b = ȳ − a·x̄", "note": L(
            "Sxy = Σ(xᵢ − x̄)(yᵢ − ȳ), Sxx = Σ(xᵢ − x̄)².",
            "Sxy = Σ(xᵢ − x̄)(yᵢ − ȳ), Sxx = Σ(xᵢ − x̄)².",
            "Sxy = Σ(xᵢ − x̄)(yᵢ − ȳ), Sxx = Σ(xᵢ − x̄)².",
        )},
        {"name": L("Коэффициент детерминации", "Coefficient of determination", "Determinatsiya koeffitsiyenti"), "expr": "R² = 1 − SSres / SStot", "note": L(
            "SSres — сумма квадратов остатков, SStot — общий разброс y около среднего.",
            "SSres is the residual sum of squares, SStot is the total variation of y about its mean.",
            "SSres — qoldiqlar kvadratlari yig‘indisi, SStot — y ning o‘rtacha atrofidagi umumiy tarqoqligi.",
        )},
    ],
    "geometry": [
        {"name": L("Расстояние до плоскости", "Distance to a plane", "Tekislikkacha masofa"), "expr": "d = |ax₀ + by₀ + cz₀ + d| / √(a² + b² + c²)", "note": L(
            "Плоскость задана уравнением ax + by + cz + d = 0, точка — (x₀, y₀, z₀).",
            "The plane is ax + by + cz + d = 0 and the point is (x₀, y₀, z₀).",
            "Tekislik ax + by + cz + d = 0, nuqta (x₀, y₀, z₀) bilan berilgan.",
        )},
        {"name": L("Площадь через векторное произведение", "Area via cross product", "Vektor ko‘paytma orqali yuza"), "expr": "S = ½ |u × v|", "note": L(
            "Для треугольника, построенного на векторах u и v.",
            "For the triangle spanned by vectors u and v.",
            "u va v vektorlari ustida qurilgan uchburchak uchun.",
        )},
    ],
    "probability": [
        {"name": L("Формула Байеса", "Bayes' formula", "Bayes formulasi"), "expr": "P(A|B) = P(B|A)·P(A) / P(B)", "note": L(
            "Позволяет обновить вероятность гипотезы после наблюдения события B.",
            "Updates the probability of a hypothesis after observing event B.",
            "B hodisasi kuzatilgandan keyin gipoteza ehtimolini yangilaydi.",
        )},
        {"name": L("Дисперсия", "Variance", "Dispersiya"), "expr": "Var(X) = E[X²] − (E[X])²", "note": L(
            "Стандартное отклонение σ = √Var(X) измеряется в тех же единицах, что и X.",
            "The standard deviation σ = √Var(X) is measured in the same units as X.",
            "Standart chetlanish σ = √Var(X) X bilan bir xil birliklarda o‘lchanadi.",
        )},
    ],
    "numerical-methods": [
        {"name": L("Метод Ньютона", "Newton's method", "Nyuton usuli"), "expr": "xₙ₊₁ = xₙ − f(xₙ) / f′(xₙ)", "note": L(
            "Требует f′(xₙ) ≠ 0 и хорошего начального приближения.",
            "Requires f′(xₙ) ≠ 0 and a good initial guess.",
            "f′(xₙ) ≠ 0 va yaxshi boshlang‘ich yaqinlashuv talab qiladi.",
        )},
        {"name": L("Метод трапеций", "Trapezoidal rule", "Trapetsiya qoidasi"), "expr": "∫ₐᵇ f ≈ h/2 · (f₀ + 2f₁ + … + 2fₙ₋₁ + fₙ)", "note": L(
            "h = (b − a)/n — шаг сетки. Чем больше n, тем точнее приближение.",
            "h = (b − a)/n is the grid step. Larger n gives a more accurate approximation.",
            "h = (b − a)/n — to‘r qadami. n qancha katta bo‘lsa, yaqinlashuv shuncha aniq.",
        )},
    ],
}

EXTRA_TIPS = {
    "linear-algebra": [
        L("Перед умножением A·B проверьте размеры: (m×n)·(n×k) даёт m×k.", "Before multiplying A·B check the shapes: (m×n)·(n×k) gives m×k.", "A·B ni ko‘paytirishdan oldin o‘lchamlarni tekshiring: (m×n)·(n×k) natijasi m×k."),
        L("Если det A = 0, не пытайтесь делить на него: обратной матрицы нет.", "If det A = 0, do not divide by it: the inverse does not exist.", "Agar det A = 0 bo‘lsa, unga bo‘lishga urinmang: teskari matritsa yo‘q."),
    ],
    "calculus": [
        L("Проверяйте область определения до дифференцирования и интегрирования.", "Check the domain before differentiating or integrating.", "Differensiallash va integrallashdan oldin aniqlanish sohasini tekshiring."),
        L("Не забывайте +C у неопределённого интеграла.", "Do not forget +C for an indefinite integral.", "Noaniq integralda +C ni unutmang."),
    ],
    "regression": [
        L("Всегда стройте график данных: линейная модель подходит не всегда.", "Always plot the data: a linear model is not always appropriate.", "Har doim ma’lumotlar grafigini tuzing: chiziqli model har doim mos kelavermaydi."),
        L("Не экстраполируйте далеко за пределы наблюдаемых x.", "Do not extrapolate far beyond the observed range of x.", "Kuzatilgan x oralig‘idan ancha tashqariga ekstrapolyatsiya qilmang."),
    ],
    "geometry": [
        L("Рисуйте эскиз: он помогает выбрать формулу и проверить знак.", "Draw a sketch: it helps choose the formula and check signs.", "Eskiz chizing: u formula tanlash va ishorani tekshirishga yordam beradi."),
        L("Для 3D-задач чаще используйте векторное произведение и нормаль.", "For 3D problems use the cross product and normals more often.", "3D masalalarda vektor ko‘paytma va normaldan ko‘proq foydalaning."),
    ],
    "probability": [
        L("Проверяйте, что сумма вероятностей всех исходов равна 1.", "Check that the probabilities of all outcomes sum to 1.", "Barcha natijalar ehtimolliklari yig‘indisi 1 ga tengligini tekshiring."),
        L("«Хотя бы один» часто проще посчитать через противоположное событие.", "“At least one” is often easier through the complement.", "«Kamida bitta» ko‘pincha qarama-qarshi hodisa orqali osonroq hisoblanadi."),
    ],
    "numerical-methods": [
        L("Для бисекции сначала убедитесь, что f(a) и f(b) имеют разные знаки.", "For bisection first make sure f(a) and f(b) have opposite signs.", "Biseksiya uchun avval f(a) va f(b) ishoralari farq qilishiga ishonch hosil qiling."),
        L("Сравнивайте результаты двух методов: совпадение повышает доверие.", "Compare results from two methods: agreement increases confidence.", "Ikki usul natijalarini solishtiring: mos kelishi ishonchni oshiradi."),
    ],
}

for _section in SECTIONS:
    _extra = LEARNING.get(_section["slug"], {})
    _section["basics"] = _extra.get("basics", [])
    _section["examples"] = _extra.get("examples", [])
    _section["theory"].extend(EXTRA_THEORY.get(_section["slug"], []))
    _section["concepts"].extend(EXTRA_CONCEPTS.get(_section["slug"], []))
    _section["formulas"].extend(EXTRA_FORMULAS.get(_section["slug"], []))
    _section["tips"].extend(EXTRA_TIPS.get(_section["slug"], []))

FORMULA_GROUPS = [
    {
        "title": L("Базовые тождества", "Core identities", "Asosiy ayniyatlar"),
        "items": [
            {"name": L("Квадрат суммы", "Square of a sum", "Yig‘indi kvadrati"), "expr": "(a + b)² = a² + 2ab + b²", "note": L("Раскрытие скобок.", "Expanding brackets.", "Qavslarni ochish.")},
            {"name": L("Разность квадратов", "Difference of squares", "Kvadratlar ayirmasi"), "expr": "a² − b² = (a − b)(a + b)", "note": L("Полезна для сокращения дробей.", "Useful for simplifying fractions.", "Kasrlarni qisqartirishda foydali.")},
            {"name": L("Основное тригонометрическое", "Pythagorean identity", "Asosiy trigonometrik ayniyat"), "expr": "sin²x + cos²x = 1", "note": L("Следует из единичной окружности.", "Follows from the unit circle.", "Birlik aylanadan kelib chiqadi.")},
            {"name": L("Формула Эйлера", "Euler's formula", "Eyler formulasi"), "expr": "e^(iπ) + 1 = 0", "note": L("Связывает пять фундаментальных констант.", "Links five fundamental constants.", "Beshta fundamental konstantani bog‘laydi.")},
            {"name": L("Логарифм произведения", "Logarithm of a product", "Ko‘paytma logarifmi"), "expr": "log(ab) = log a + log b", "note": L("Для a, b > 0.", "For a, b > 0.", "a, b > 0 uchun.")},
        ],
    },
    {
        "title": L("Производные", "Derivatives", "Hosilalar"),
        "items": [
            {"name": L("Степенная", "Power", "Daraja"), "expr": "(xⁿ)′ = n xⁿ⁻¹", "note": L("Основное правило дифференцирования.", "The basic differentiation rule.", "Asosiy differensiallash qoidasi.")},
            {"name": L("Синус и косинус", "Sine and cosine", "Sinus va kosinus"), "expr": "(sin x)′ = cos x;  (cos x)′ = −sin x", "note": L("x в радианах.", "x in radians.", "x radianlarda.")},
            {"name": L("Экспонента", "Exponential", "Eksponenta"), "expr": "(eˣ)′ = eˣ", "note": L("Единственная функция, равная своей производной.", "The function equal to its own derivative.", "O‘z hosilasiga teng funksiya.")},
            {"name": L("Логарифм", "Logarithm", "Logarifm"), "expr": "(ln x)′ = 1/x", "note": L("Для x > 0.", "For x > 0.", "x > 0 uchun.")},
            {"name": L("Сложная функция", "Chain rule", "Murakkab funksiya"), "expr": "(f(g(x)))′ = f′(g(x))·g′(x)", "note": L("Правило цепочки.", "The chain rule.", "Zanjir qoidasi.")},
        ],
    },
    {
        "title": L("Интегралы", "Integrals", "Integrallar"),
        "items": [
            {"name": L("Степенная", "Power", "Daraja"), "expr": "∫xⁿ dx = xⁿ⁺¹/(n+1) + C", "note": L("Для n ≠ −1.", "For n ≠ −1.", "n ≠ −1 uchun.")},
            {"name": L("Обратная", "Reciprocal", "Teskari"), "expr": "∫dx/x = ln|x| + C", "note": L("Для x ≠ 0.", "For x ≠ 0.", "x ≠ 0 uchun.")},
            {"name": L("Экспонента", "Exponential", "Eksponenta"), "expr": "∫eˣ dx = eˣ + C", "note": L("Константа интегрирования обязательна.", "The constant of integration is required.", "Integrallash konstantasi shart.")},
            {"name": L("Синус и косинус", "Sine and cosine", "Sinus va kosinus"), "expr": "∫sin x dx = −cos x + C", "note": L("∫cos x dx = sin x + C.", "∫cos x dx = sin x + C.", "∫cos x dx = sin x + C.")},
            {"name": L("По частям", "Integration by parts", "Bo‘laklab integrallash"), "expr": "∫u dv = uv − ∫v du", "note": L("Выбор u и dv — ключ к успеху.", "Choosing u and dv is the key.", "u va dv ni tanlash muvaffaqiyat kaliti.")},
        ],
    },
    {
        "title": L("Ряды и приближения", "Series and approximations", "Qatorlar va yaqinlashuvlar"),
        "items": [
            {"name": L("Геометрический ряд", "Geometric series", "Geometrik qator"), "expr": "Σ qⁿ = 1/(1−q), |q| < 1", "note": L("Сумма бесконечной геометрической прогрессии.", "Sum of an infinite geometric progression.", "Cheksiz geometrik progressiya yig‘indisi.")},
            {"name": L("Экспонента", "Exponential", "Eksponenta"), "expr": "eˣ = Σ xⁿ/n!", "note": L("Сходится для всех x.", "Converges for all x.", "Barcha x uchun yaqinlashadi.")},
            {"name": L("Синус", "Sine", "Sinus"), "expr": "sin x = x − x³/3! + x⁵/5! − …", "note": L("Ряд Тейлора в нуле.", "Taylor series at zero.", "Noldagi Teylor qatori.")},
            {"name": L("Косинус", "Cosine", "Kosinus"), "expr": "cos x = 1 − x²/2! + x⁴/4! − …", "note": L("Ряд Тейлора в нуле.", "Taylor series at zero.", "Noldagi Teylor qatori.")},
            {"name": L("Бином Ньютона", "Binomial theorem", "Nyuton binomi"), "expr": "(1+x)ⁿ = Σ C(n,k) xᵏ", "note": L("Для целых n ≥ 0.", "For integer n ≥ 0.", "Butun n ≥ 0 uchun.")},
        ],
    },
]


REFERENCE = {
    "notation": [
        {"symbol": "ℝ", "meaning": L("Множество вещественных чисел", "Set of real numbers", "Haqiqiy sonlar to‘plami")},
        {"symbol": "∈", "meaning": L("Принадлежит множеству", "Belongs to a set", "To‘plamga tegishli")},
        {"symbol": "Σ", "meaning": L("Сумма по индексу", "Sum over an index", "Indeks bo‘yicha yig‘indi")},
        {"symbol": "Π", "meaning": L("Произведение по индексу", "Product over an index", "Indeks bo‘yicha ko‘paytma")},
        {"symbol": "∫", "meaning": L("Интеграл", "Integral", "Integral")},
        {"symbol": "∂", "meaning": L("Частная производная", "Partial derivative", "Xususiy hosila")},
        {"symbol": "Δ", "meaning": L("Приращение или определитель", "Increment or determinant", "Orttirma yoki determinant")},
        {"symbol": "λ", "meaning": L("Собственное значение", "Eigenvalue", "Xos qiymat")},
        {"symbol": "Aᵀ", "meaning": L("Транспонированная матрица", "Transposed matrix", "Transponirlangan matritsa")},
        {"symbol": "A⁻¹", "meaning": L("Обратная матрица", "Inverse matrix", "Teskari matritsa")},
        {"symbol": "det A", "meaning": L("Определитель матрицы", "Matrix determinant", "Matritsa determinanti")},
        {"symbol": "rank A", "meaning": L("Ранг матрицы", "Matrix rank", "Matritsa rangi")},
        {"symbol": "x̄", "meaning": L("Выборочное среднее", "Sample mean", "Tanlanma o‘rtacha")},
        {"symbol": "σ", "meaning": L("Стандартное отклонение", "Standard deviation", "Standart og‘ish")},
        {"symbol": "R²", "meaning": L("Коэффициент детерминации", "Coefficient of determination", "Determinatsiya koeffitsiyenti")},
    ],
    "constants": [
        {"symbol": "π ≈ 3.14159265", "meaning": L("Отношение длины окружности к диаметру", "Circumference-to-diameter ratio", "Aylana uzunligining diametrga nisbati")},
        {"symbol": "e ≈ 2.71828183", "meaning": L("Основание натурального логарифма", "Base of the natural logarithm", "Natural logarifm asosi")},
        {"symbol": "φ ≈ 1.61803399", "meaning": L("Золотое сечение", "Golden ratio", "Oltin nisbat")},
        {"symbol": "g ≈ 9.80665 м/с²", "meaning": L("Стандартное ускорение свободного падения", "Standard gravitational acceleration", "Standart erkin tushish tezlanishi")},
        {"symbol": "i", "meaning": L("Мнимая единица, i² = −1", "Imaginary unit, i² = −1", "Mavhum birlik, i² = −1")},
    ],
    "syntax": [
        {"input": "x**2 + 3*x − 4", "meaning": L("Степени и многочлены", "Powers and polynomials", "Darajalar va ko‘phadlar")},
        {"input": "sqrt(2), pi, E", "meaning": L("Корни и константы", "Roots and constants", "Ildizlar va konstantalar")},
        {"input": "sin(x), cos(x), tan(x)", "meaning": L("Тригонометрические функции (радианы)", "Trigonometric functions (radians)", "Trigonometrik funksiyalar (radianlar)")},
        {"input": "exp(x), log(x), log(x, 10)", "meaning": L("Экспонента и логарифмы", "Exponential and logarithms", "Eksponenta va logarifmlar")},
        {"input": "1/2, 0.25, −3", "meaning": L("Дроби, десятичные и отрицательные числа", "Fractions, decimals and negatives", "Kasrlar, o‘nlik va manfiy sonlar")},
        {"input": "[[1, 2], [3, 4]]", "meaning": L("Матрица в виде вложенных списков", "A matrix as nested lists", "Ichma-ich ro‘yxat ko‘rinishidagi matritsa")},
    ],
    "glossary": [
        {"term": L("Область определения", "Domain", "Aniqlanish sohasi"), "meaning": L("Все допустимые значения аргумента.", "All admissible argument values.", "Argumentning barcha joiz qiymatlari.")},
        {"term": L("Область значений", "Range", "Qiymatlar sohasi"), "meaning": L("Все значения, которые принимает функция.", "All values the function can take.", "Funksiya qabul qiladigan barcha qiymatlar.")},
        {"term": L("Асимптота", "Asymptote", "Asimptota"), "meaning": L("Прямая, к которой график приближается, но не пересекает.", "A line the graph approaches but does not cross.", "Grafik yaqinlashadigan, lekin kesib o‘tmaydigan to‘g‘ri chiziq.")},
        {"term": L("Монотонность", "Monotonicity", "Monotonlik"), "meaning": L("Поведение функции: возрастание или убывание на интервале.", "Whether a function increases or decreases on an interval.", "Funksiyaning oraliqda o‘sishi yoki kamayishi.")},
        {"term": L("Выборка", "Sample", "Tanlanma"), "meaning": L("Подмножество данных, по которому делают выводы.", "A subset of data used for inference.", "Xulosa qilish uchun ishlatiladigan ma’lumotlar qismi.")},
        {"term": L("Генеральная совокупность", "Population", "Bosh to‘plam"), "meaning": L("Все объекты, о которых делается вывод.", "All objects about which conclusions are drawn.", "Xulosa qilinadigan barcha obyektlar.")},
    ],
    "pitfalls": [
        {"problem": L("Деление на ноль", "Division by zero", "Nolga bo‘linish"), "fix": L("Проверьте знаменатели и det A ≠ 0.", "Check denominators and det A ≠ 0.", "Maxrajlar va det A ≠ 0 ni tekshiring.")},
        {"problem": L("Потеря области определения", "Lost domain", "Aniqlanish sohasini yo‘qotish"), "fix": L("Учитывайте ограничения log, sqrt и дробей.", "Respect restrictions of log, sqrt and fractions.", "log, sqrt va kasrlarning cheklovlarini hisobga oling.")},
        {"problem": L("Неверные единицы угла", "Wrong angle units", "Noto‘g‘ri burchak birligi"), "fix": L("Тригонометрия в лаборатории использует радианы.", "Trigonometry in the lab uses radians.", "Laboratoriyada trigonometriya radianlardan foydalanadi.")},
        {"problem": L("Слишком высокая степень полинома", "Polynomial degree too high", "Polinom darajasi juda yuqori"), "fix": L("Степень должна быть меньше числа точек.", "Degree must be less than the number of points.", "Daraja nuqtalar sonidan kichik bo‘lishi kerak.")},
        {"problem": L("Расхождение численного метода", "Numerical divergence", "Raqamli usulning uzoqlashishi"), "fix": L("Уменьшите шаг, смените начальное приближение или метод.", "Reduce the step, change the initial guess or method.", "Qadamni kamaytiring, boshlang‘ich qiymat yoki usulni o‘zgartiring.")},
    ],
}
