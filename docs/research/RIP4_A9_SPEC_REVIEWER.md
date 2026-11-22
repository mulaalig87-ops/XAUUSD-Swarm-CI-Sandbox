# RIP-4 — A9 attacker specification, written by the reviewer (ChatGPT) — transcribed verbatim

Source: the reviewer's reply to round RIP4-DESIGN-R1, received in the founder's chat 2026-12-01 07:43 as a text file
(sha256 of the whole received file 5d7590bdc9e9a21292f4111478ae27769554383da37525e175c19870023fc104). The block between the two rules below is lines 87–402 of that file,
**copied byte for byte, unedited** (sha256 of the block 72cb4e5f2ff1131fda32385fe3c8dd3b50dc04125c12b7525995d9348a3aa91a). Claude did not write, shorten or improve any of it.

Where the received text has **gaps** (mathematical symbols lost when the reply was copied out of the chat), they are
not filled here: each one is listed in §Q as a question to the specifier, and the implementation of that point is
**stopped** until the specifier's answer is recorded verbatim.

---

A9 — Supervised Statistical Discrimination Attacker

مواصفة المراجع

الهدف: بناء مهاجم إحصائي متعدد الفئات يحاول استنتاج الأصل والفترة والهوية المشتركة من السلاسل المحوّلة، باستخدام إحصاءات التوزيع والاعتماد الزمني والطيفي.

نطاقه: S-ind وS-pool g=4 وg=16، في W1 وW2، مع تدريب مستقل لكل عالم وسيناريو.

### 2.1 المدخلات والمخرجات

المدخل الوحيد للمهاجم عند التنبؤ هو:

x=(x_1,\\ldots,x_{512})

حيث:

x_t=\\kappa\\tilde r_t

لا يحصل A9 على:

* κ أو قيمتها.

* هوية العائلة.

* بذور التوليد.

* التسميات الحقيقية.

* ملفات النتائج السابقة.

* ملفات Vault أو Ledger السرية.

المخرج هو تنبؤ واحد من 16 صنفاً:

c=4a+p

حيث رقم الأصل من 0 إلى 3، و رقم الفترة من 0 إلى 3، وفق ترتيب الفئات الرسمي الذي يثبته التصميم المجمد.

ويُشتق منه:

* Asset prediction = .

* Period prediction = .

* Joint prediction = .

### 2.2 استخراج الميزات

يستخرج A9 متجه ميزات ثابتاً من 43 قيمة لكل سلسلة، بالترتيب التالي.

أولاً: ميزات المستوى والتشتت — 3 ميزات

* المتوسط الحسابي للسلسلة.

* لوغاريتم RMS:

\\log(\\max(\\sqrt{\\operatorname{mean}(x^2)},10^{-12}))

3\. لوغاريتم MAD:

\\log(\\max(\\operatorname{median}(|x-\\operatorname{median}(x)|),10^{-12}))

ثانياً: شكل التوزيع — ميزتان

* الالتواء Skewness باستخدام العزم المركزي الثالث مقسوماً على الانحراف المعياري للقوة الثالثة.

* التفلطح الزائد Excess Kurtosis باستخدام العزم المركزي الرابع مقسوماً على الانحراف المعياري للقوة الرابعة، ثم طرح 3.

ثالثاً: الكميات — 8 ميزات

6–10. كميات السلسلة عند:

q\\in\\{0.05,0.25,0.50,0.75,0.95\\}

11–13. كميات القيمة المطلقة عند:

q\\in\\{0.50,0.90,0.99\\}

تستخدم جميع الكميات طريقة الاستيفاء الخطي `linear`.

رابعاً: الإشارات — ميزتان

14\. نسبة القيم الموجبة إلى عدد القيم الكلي.

15\. نسبة حالات تغير الإشارة بين كل نقطتين متتاليتين، أي عدد الحالات التي يكون فيها ، مقسوماً على 511.

خامساً: الاعتماد الزمني — 24 ميزة

نحسب الارتباط الذاتي عند التأخيرات:

lag=1,\\ldots,8

لكل سلسلة من السلاسل الثلاث:

* بعد طرح متوسطه.

* بعد طرح متوسطه.

* بعد طرح متوسطه.

تعريف الارتباط عند التأخير :

ACF(k)=
\\frac{\\sum_{t=1}^{512-k}y_t y_{t+k}}
{\\sum_{t=1}^{512}y_t^2}

إذا كان المقام صفراً، تكون القيمة صفراً.

سادساً: ميزات الطيف — 4 ميزات

* نحسب `rFFT` للسلسلة بعد طرح متوسطها.

* القدرة الطيفية لكل تردد هي مربع القيمة المطلقة لمعامل Fourier مقسوماً على 512.

* نجمع القدرة في النطاقات التالية:

| الميزة | نطاق الفهارس |
| ------ | ------------ |
| 40     | 1–4          |
| 41     | 5–16         |
| 42     | 17–64        |
| 43     | 65–256       |

نأخذ لوغاريتم مجموع القدرة، مع أرضية .

لا نستخدم نافذة إضافية، ولا نطبع كل سلسلة على حدة، ولا نزيل أثر المقياس κ؛ لأن المقياس نفسه قد يحمل معلومة مفيدة للمهاجم.

### 2.3 تكوين بيانات التطوير

لكل عالم ولكل فئة من الفئات الست عشرة:

* الحد الأقصى المسموح به: 2000 سلسلة تطوير.

* نستخدم 2000 سلسلة لكل فئة ولكل عالم.

* لا تستخدم بيانات الاختبار أو نتائج RIP-3 في التدريب.

* تُنشأ مجموعات مستقلة لكل سيناريو.

| السيناريو | السلاسل لكل فئة | العائلات لكل فئة | حجم العائلة |
| --------- | --------------- | ---------------- | ----------- |
| S-ind     | 2000            | 2000             | 1           |
| g=4       | 2000            | 500              | 4           |
| g=16      | 2000            | 125              | 16          |

في S-pool، تشترك جميع أعضاء العائلة الواحدة في κ واحدة، ولكل عائلة κ مستقلة. وتكون مسارات الأعضاء مستقلة وفق مولد العالم.

يجب أن تكون محاكاة التطوير خاصة بـA9، وليست نسخاً من مسارات الاختبار.

### 2.4 تجميع العائلة

في S-ind، تدخل ميزات السلسلة الواحدة مباشرة إلى النموذج.

في S-pool، نحسب متجه ميزات كل عضو على حدة، ثم نحسب المتوسط الحسابي لكل ميزة عبر أفراد العائلة:

F_{\\text{family}}=\\frac{1}{g}\\sum_{i=1}^{g}F_i

ثم يصدر النموذج تنبؤاً واحداً للعائلة.

لا ندمج السلاسل زمنياً في سلسلة أطول، ولا نسمح بتنبؤ منفصل لكل عضو في سيناريو التجميع.

### 2.5 النموذج: Regularized Linear Discriminant Analysis

نستخدم نموذج LDA متعدد الفئات، مع مصفوفة تغاير مشتركة ومنكمشة.

ننشئ نموذجاً مستقلاً لكل زوج:

(world,scenario)

أي ستة نماذج مستقلة:

* W1/S-ind

* W1/g4

* W1/g16

* W2/S-ind

* W2/g4

* W2/g16

المعالجة المسبقة:

لكل ميزة ، نحسب متوسطها وانحرافها المعياري من بيانات التدريب فقط:

z_j=\\frac{f_j-\\mu_j}{\\max(\\sigma_j,10^{-12})}

لا يعاد تقدير هذه القيم من الاختبار.

المعاملات الثابتة:

| المعامل               | القيمة                       |
| --------------------- | ---------------------------- |
| عدد الفئات            | 16                           |
| عدد الميزات           | 43                           |
| حجم التدريب           | 2000 سلسلة لكل فئة           |
| Standardization       | متوسط وانحراف بيانات التدريب |
| Covariance shrinkage  | 0.10                         |
| Priors                | متساوية بين الفئات           |
| Regularization إضافي  | لا يوجد                      |
| اختيار النموذج        | لا يوجد                      |
| Feature selection     | لا يوجد                      |
| Hyperparameter tuning | ممنوع                        |

تُحسب مصفوفة التغاير داخل الفئات:

S=\\frac{1}{N-K}
\\sum_{c=1}^{K}
\\sum_{i:y_i=c}
(z_i-\\mu_c)(z_i-\\mu_c)^T

حيث .

ثم:

\\Sigma=0.9S+0.1I

وتُستخدم هذه المصفوفة المشتركة في دالة التمييز:

\\delta_c(z)=
\\mu_c^T\\Sigma^{-1}z
-\\frac12\\mu_c^T\\Sigma^{-1}\\mu_c

مع prior متساوٍ لجميع الفئات، فلا يوجد حد إضافي لتفضيل فئة معينة.

### 2.6 قاعدة القرار وكسر التعادل

يختار A9 الفئة ذات أعلى قيمة لدالة التمييز:

\\hat c=\\arg\\max_{c\\in\\{0,\\ldots,15\\}}\\delta_c(z)

إذا تعادلت قيمتان أو أكثر تعادلاً عددياً، يختار أصغر معرف فئة.

لا يوجد:

* تخمين عشوائي.

* إعادة محاولة.

* رفض للتنبؤ.

* استخدام لتسميات الاختبار.

* تصحيح يدوي للتنبؤ.

### 2.7 الحتمية والبذور

* يستخدم A9 قاعدة التطوير 6451 فقط.

* تستخدم مولدات NumPy `PCG64`.

* تُشتق البذور الفرعية باستخدام `SeedSequence` من عناصر ثابتة: البذرة الأساسية، رمز العالم، معرف الفئة، رمز السيناريو، رقم العائلة، ورقم العضو.

* تسجل خريطة اشتقاق البذور في BUILD قبل إنشاء بيانات الاختبار.

* لا تستخدم أي بذرة اختبار أو Bootstrap لتدريب النموذج.

* عدد الخيوط = 1.

* تثبت إصدارات Python وNumPy ومكتبات الحساب، وتسجل بيئة التنفيذ.

* لا توجد عمليات بحث عشوائية أو اختيار نموذج أو tuning.

إذا تغيرت أي ميزة أو معاملة أو قاعدة قرار، فهذا تغيير في مواصفة A9 وليس تصحيحاً تنفيذياً عادياً.

### 2.8 مثال مطابقة صغير

اختبار حتمي خاص بقاعدة كسر التعادل:

* افترض أن جميع مراكز الفئات الست عشرة تساوي متجه الصفر.

* مصفوفة التغاير هي مصفوفة الوحدة.

* متجه الاختبار هو متجه الصفر.

في هذه الحالة تكون قيم التمييز متساوية لكل الفئات، وبالتالي:

\\hat c=0

ويكون الناتج:

| الهدف  | التنبؤ |
| ------ | ------ |
| Joint  | 0      |
| Asset  | 0      |
| Period | 0      |

هذا اختبار مطابق لقاعدة التعادل، وليس بديلاً عن اختبار كامل لتدريب النموذج واستخراج الميزات.

### 2.9 شروط قبول تنفيذ A9

قبل إغلاق BUILD:

* اختبار أن عدد الميزات 43 وبالترتيب المحدد.

* اختبار ثبات الميزات لنفس المدخل.

* اختبار أن تغيير κ يغير الميزات حيث يلزم، ولا يسبب تطبيعاً يزيل المقياس.

* اختبار أن S-pool يصدر تنبؤاً واحداً لكل عائلة.

* اختبار أن κ مشتركة داخل العائلة في بيانات التطوير.

* اختبار عدم استخدام أي بيانات اختبار أثناء التدريب.

* اختبار إعادة التدريب وإعادة التنبؤ بصورة متطابقة في البيئة المجمدة.

* اختبار كسر التعادل.

* اختبار عدم قراءة Vault أو Ledger السري.

* اختبار إعادة حساب النتائج من ملفات الوظائف الخام.

هذه هي مواصفة A9 التي أوصي بتثبيتها. لا أسمح بإضافة ميزات أو تغيير النموذج أو معاملاته بعد رؤية بيانات الاختبار.

---

## Q. Questions to the specifier (asked in round R2; answered in round R3, see §A)
| # | Received line | Gap or conflict | Question |
|---|---|---|---|
| Q1 | 127–131 | the three formulas after "Asset prediction =", "Period prediction =", "Joint prediction =" are empty | Write them. (The RIP-3 code labels are (asset, period) pairs; is asset = ⌊c/4⌋ and period = c mod 4?) |
| Q2 | 123 | "the official class order fixed by the frozen design" | Is the order asset index 0–3 = `reid.ASSETS` order and period 0–3 = `reid.PERIODS` order? |
| Q3 | 171 | the condition after "يكون فيها" is empty | Write the sign-change condition, including how x_t = 0 is counted. |
| Q4 | 179–185 | the three series whose ACF is taken are empty ("بعد طرح متوسطه" three times) | Name the three series (e.g. x, \|x\|, x²?) and their order in features 16–39. |
| Q5 | 210 | the floor value after "مع أرضية" is empty | Give the floor of the band power before the log. |
| Q6 | 300 | "حيث ." — N and K are not defined in the received text | Confirm N = number of training vectors, K = 16. |
| Q7 | 151–153, 274 | "standard deviation" without a divisor | ddof = 0 (population) or 1, for skewness, kurtosis and the z-score? |
| Q8 | 220–232, 284 | S-pool training unit: the table gives 500 / 125 families per class, the parameter table says 2000 series per class | In g4 / g16 is the LDA fitted on the family-mean vectors (500 / 125 per class) or on the 2000 single-series vectors (prediction on the family mean)? |
| Q9 | 340 | "world code", "scenario code" have no numeric values; the order of the SeedSequence elements | Give the integer codes (proposal for the record only, not a choice: W1 = 0, W2 = 1; S-ind = 0, g4 = 1, g16 = 2) and confirm the element order base, world, class, scenario, family, member. |
| Q10 | 320 | "numerical tie" | Exact equality of δ_c (as `numpy.argmax` gives), or a tolerance? |


## A. The specifier's answers to Q1–Q10 — verbatim
Source: the reviewer's reply to round RIP4-DESIGN-R2, received 2026-12-01 07:48 (sha256 of the received file
8e0a5338a9aa0a9369a5c8ea99efebba8128997e13e785f1cab1759173a9a0ef). The block below is lines 23–198 of that file, byte for byte (sha256 e7753836d3c82913b85d47e3adfc15f7422e46b336743826f6aa92f26e46711c).

---

Q1 — اشتقاق التنبؤات

تكون المعادلات النصية:

```text
asset_prediction = floor(c / 4)
period_prediction = c % 4
joint_prediction = c
```

حيث `c` عدد صحيح من 0 إلى 15. لا يُجرى أي تقريب أو إعادة ترميز بعد اختيار الفئة.

Q2 — ترتيب الفئات

نعم. ترتيب الفئات يجب أن يطابق ترتيب الثوابت في نسخة RIP-3 المجمدة عند commit `8059bd2`:

```text
asset index 0..3  = position in reid.ASSETS
period index 0..3 = position in reid.PERIODS
class_id = 4 * asset_index + period_index
```

يُمنع ترتيب الأصول أو الفترات أبجدياً أو إعادة ترتيبها. يجب أن يسجل BUILD القائمتين الفعليتين في ملف manifest حتى يمكن التحقق من ترتيب الفئات دون الاعتماد على التخمين.

Q3 — شرط تغير الإشارة

```text
sign_change_count = count(x[t] * x[t+1] < 0)
sign_change_fraction = sign_change_count / 511
```

الصفر لا يُحسب تغيراً للإشارة. إذا كانت إحدى القيمتين صفراً، فلا تُحسب تلك الوصلة كتغير إشارة.

Q4 — سلاسل ACF الثلاث

الترتيب المحدد للميزات 16–39 هو:

```text
Series 1: x
Series 2: abs(x)
Series 3: x squared
```

قبل حساب ACF، يُطرح متوسط كل سلسلة من عناصرها.

توزيع الميزات:

```text
Features 16-23: ACF of x, lags 1-8
Features 24-31: ACF of abs(x), lags 1-8
Features 32-39: ACF of x squared, lags 1-8
```

ويظل تعريف ACF الموجود في المواصفة كما هو، وإذا كان المقام صفراً تكون النتيجة صفراً.

Q5 — أرضية القدرة الطيفية

```text
spectral_feature = log(max(sum_of_band_power, 1e-12))
```

تُطبق الأرضية على مجموع القدرة داخل النطاق، قبل أخذ اللوغاريتم، وليس على كل معامل Fourier منفرداً.

Q6 — تعريف N وK

```text
K = 16
N = number of training vectors actually supplied to the LDA
```

وبالتالي:

| السيناريو | متجهات التدريب لكل فئة | N الكلي |
| --------- | ---------------------- | ------- |
| S-ind     | 2000                   | 32000   |
| g4        | 500                    | 8000    |
| g16       | 125                    | 2000    |

في S-pool، متجه التدريب الواحد هو متجه متوسط ميزات العائلة، وليس متجه كل عضو منفرداً.

Q7 — ddof والانحراف المعياري

يُستخدم:

```text
ddof = 0
```

في جميع حسابات الانحراف المعياري، سواء في Skewness وExcess Kurtosis أو في Standardization.

هناك تفصيل مهم: النص الموجود في الملف يقول إن مقام Standardization هو `max(sigma, 1e-12)`، لكن المواصفة التي قدمتها سابقاً حددت أن الانحراف المعياري الأقل من `1e-12` يُستبدل بـ `1`. يجب المحافظة على القاعدة الأصلية، لا تغييرها بصمت:

```text
if sigma < 1e-12:
    standardization_denominator = 1.0
else:
    standardization_denominator = sigma
```

وبالنسبة إلى Skewness وExcess Kurtosis، إذا كان الانحراف المعياري للسلسلة صفراً، تكون الميزتان صفراً؛ لا يُسمح بإنتاج NaN أو Inf.

Q8 — وحدة تدريب S-pool

التدريب يكون على متجهات العائلات بعد حساب متوسط ميزات أفراد كل عائلة.

```text
g4: 500 family vectors per class
g16: 125 family vectors per class
```

أما 2000 فهو عدد السلاسل الخام لكل فئة، وليس عدد متجهات التدريب في S-pool.

يُدرب LDA على متجه العائلة، ويصدر تنبؤاً واحداً للعائلة. لا يُدرّب على 2000 متجه فردي ثم يُختبر بمتوسط العائلة.

Q9 — أكواد البذور وترتيب العناصر

تُعتمد الأكواد التالية:

```text
Base seed:
6451

World codes:
W1 = 0
W2 = 1

Scenario codes:
S-ind = 0
g4 = 1
g16 = 2

Class code:
c = 4 * asset_index + period_index
```

ترتيب عناصر SeedSequence:

```text
(base, world, class_id, scenario, family_index, member_code)
```

والتعريف التنفيذي:

```python
SeedSequence(
    entropy=6451,
    spawn_key=(world_code, class_id, scenario_code,
               family_index, member_code)
)
```

قواعد الفهرسة:

* `family_index` يبدأ من صفر داخل كل مجموعة (world, class, scenario).

* `member_code = 0` مخصص لتوليد κ الخاصة بالعائلة.

* أعضاء العائلة يستخدمون `member_code = 1..g`.

* تُولد κ مرة واحدة لكل عائلة باستخدام مولد PCG64 مستقل، وبالصيغة `exp(rng.uniform(-2, 2))`.

* تُولد مسارات الأعضاء بمولدات PCG64 مستقلة، مع بقاء κ نفسها لجميع أعضاء العائلة.

بهذا لا تتشارك κ ومسارات الأعضاء نفس البذرة الفرعية، ولا يحدث تصادم بين غرض توليد κ وغرض توليد المسارات.

Q10 — تعريف التعادل

التعادل هو المساواة العددية الدقيقة لقيم `delta_c` بعد حسابها باستخدام float64.

```text
No tolerance.
No approximate tie.
No random tie-breaking.
```

يُختار أصغر `class_id` عند التعادل الدقيق. يمكن استخدام `numpy.argmax` على مصفوفة الدرجات المرتبة من الفئة 0 إلى الفئة 15، لأنه يعيد أول موضع عند تساوي القيم.

---

## B. Amendment by the specifier (takes precedence over line 274 of the R1 block)
- **B-1 (standardisation divisor; reviewer R3 MAJOR-1 and answer Q7):** for each feature j, with σ_j the training
  standard deviation (ddof = 0): divisor = 1.0 if σ_j < 1e-12, else σ_j. This replaces `max(σ_j, 1e-12)` in the R1
  block (line 274 of the received R1 file, which is kept above unchanged as the record).
- **Record of the discrepancy:** the reviewer describes the `max(σ_j, 1e-12)` form as a change from "the
  specification provided earlier". In the material received in this session, the only A9 text before round R3 is the
  R1 block, and its line 274 reads `max(σ_j, 1e-12)`; no other A9 text was received. The transcription was byte for
  byte. B-1 is therefore recorded as the specifier's amendment, made before the freeze.
- Skewness and excess kurtosis: 0 when the series' standard deviation is 0 (answer Q7); no NaN or Inf.

## C. Status
Q1–Q10 answered. With §A and §B, the specification leaves no choice to the implementer (Claude). Any further change
is a change of the A9 specification, made by the specifier and recorded here, never by Claude.
