# Deploying on devices 1.1: Android and iOS apps. Checked on 2026-12-08 against the Android developer pages (Play for
# On-device AI beta: AI packs up to 1.5 GB, install-time, fast-follow and on-demand delivery, device targeting by system
# on chip and RAM, consent for downloads over 200 MB outside Wi-Fi), the LiteRT Android guides (Maven packages, GPU and
# NPU acceleration, Maven artifacts litert, litert-gpu and litert-gpu-api, NNAPI deprecated in Android 15), the ML Kit GenAI APIs and AICore pages (Gemini Nano, foreground
# only), Apple's newsroom post of September 2025 on the Foundation Models framework (iOS 26, a 3 billion parameter on
# device model, guided generation, tool calling, free and offline), the Core ML documentation (compute units, model
# encryption, background updates with Background Assets) and the ExecuTorch Android and iOS guides.
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow, show
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice, setup, lab, stack

chapter('ea-mobile')
K = Kit()

K.code('frame', r'''
# A camera app's frame budget: does pre processing + model + post processing + drawing fit in one frame?
def frame_ms(pre, model, post, draw):
    return pre + model + post + draw

fps = 30
budget = 1000 / fps
for name, model in [("float32 on CPU", 42.0), ("int8 on CPU", 16.0), ("int8 on NPU", 4.5)]:
    total = frame_ms(pre=3.0, model=model, post=2.0, draw=4.0)
    verdict = "fits" if total <= budget else f"misses, so only {1000 / total:.0f} frames per second"
    print(f"{name:15s} total {total:5.1f} ms of {budget:.1f} ms -> {verdict}")
''')

K.code('delivery', r'''
# Choose how to ship the model: inside the app, right after install, or when the user first needs it
def delivery(model_mb, needed_at_launch, used_by_few):
    if model_mb > 1500:
        return "too big for one AI pack (1.5 GB): split it, shrink it, or host it yourself"
    if needed_at_launch:
        return "install-time: guaranteed present, but the store download grows"
    if used_by_few:
        return "on-demand: downloaded only by users who open the feature"
    return "fast-follow: downloads in the background right after install"

for mb, launch, few in [(8, True, False), (300, False, False), (900, False, True), (2400, False, False)]:
    print(f"{mb:5d} MB -> {delivery(mb, launch, few)}")
''')

ANDROID = r'''
// build.gradle.kts (app module): the LiteRT runtime and its GPU support
dependencies {
    implementation("com.google.ai.edge.litert:litert:2.X.Y")        // put the newest 2.x version here
    implementation("com.google.ai.edge.litert:litert-gpu:2.X.Y")
    implementation("com.google.ai.edge.litert:litert-gpu-api:2.X.Y")
}
'''

SWIFT = r'''
import FoundationModels

let session = LanguageModelSession()
let answer = try await session.respond(to: "Give me three tips for a tidy desk.")
print(answer.content)
'''

K.lesson('why', 'AI inside a phone app', f'''
<h3>The many small helpers in your pocket</h3>
<p>Think of a normal morning. You type a message, and the keyboard suggests the next word. You take a picture of your breakfast, and there is a small frame around your face in the front camera. You search for &ldquo;dog&rdquo; in your photos, and there he is, although you never wrote it anywhere. You watch a video in the bus without sound, and subtitles appear.</p>
<p>These were at least four neural networks, and all of them were running on your telephone. You did not notice any of them. This is the highest praise that such a feature can receive.</p>
{wwh('On device AI in apps means the model runs in your Android or iOS app instead of on a server.',
     'Instant answers, offline use, privacy, and no server bill per request.',
     'Choose a runtime (LiteRT, ExecuTorch, ONNX Runtime, Core ML) or a system AI service (Gemini Nano, Apple Foundation Models), ship the model, and keep the whole frame or request within budget.')}
<h3>Why these four run on the telephone</h3>
<p>The keyboard: every letter has to come with a suggestion in a few hundredths of a second. The way to a data centre and back takes longer. And nobody wants every letter that they type to be sent away. The frame around the face: 30 times per second, there is no other way. The search for the dog: your 8,000 photos would first have to be uploaded. The subtitles: in the tunnel there is no reception.</p>
<p>Speed, privacy, no connection. In almost every feature you will find at least one of these three reasons. If none of them applies, a server is often the simpler way. Ask yourself this first, before you begin to build.</p>
{budget([
    ['Mid range Android phone', 'CPU cores, a GPU, often an NPU', 'Apps get a few GB at most', 'A few watts, heats up quickly', 'int8 vision models, small speech models'],
    ['Flagship Android or iPhone', 'Strong NPU (tens of TOPS)', '8 to 16 GB shared', 'Same battery, better cooling', '2B to 4B language models at 4 bits'],
    ['Older phone', 'CPU only in practice', 'Little free memory', 'Small battery', 'Tiny int8 models, or a cloud fallback']])}
<p>The table is your reality. If you develop an app, then you have a new telephone in your pocket. Many of your users do not. In the store you can see which devices are really used. Often half are three years old or older. So choose the weakest device on which the feature is to work, buy one second hand, and put it on your desk. It will teach you more than any table.</p>
''', kw=['on device AI', 'mobile app', 'Android', 'iOS', 'offline', 'privacy'])

K.lesson('android', 'Android: LiteRT, system models and delivery', f'''
<h3>Three ways on Android</h3>
<p>If you want to have AI in an Android app, there are three ways, and one should know them in this order.</p>
<p>The first: use something that already exists. Google offers ready made functions under the name ML Kit: recognising text in pictures, reading barcodes, finding faces. On some newer telephones there is even a whole language model, Gemini Nano, which belongs to the system and which every app may ask while it is open. You do not have to deliver a model, and you do not have to train anything. If this is enough, stop here.</p>
<p>The second: your own model with LiteRT. The third: another runtime such as ExecuTorch or ONNX Runtime, if you already use it elsewhere.</p>
{show('build.gradle.kts', ANDROID, {3: 'The core runtime. The LiteRT guide writes the version as 2.X.Y.', 4: 'GPU acceleration for faster, cooler runs.', 5: 'The API to set GPU options.'}, lang='kotlin')}
<p>These lines tell the build tool what your app needs. The first is the runtime. The other two are for the graphics card. More is not needed to begin with. The model itself, the .tflite file, you put into the folder for assets, or you download it later.</p>
<p>If you find an instruction on the internet that talks about NNAPI, look at the date. This was the old way to the NPU. Since Android 15 it has been discontinued. New apps use the ways that the runtimes themselves bring along.</p>
<h3>How does the model get onto the telephone</h3>
<p>An app with 20 megabytes is downloaded without thinking. One with 900 makes people hesitate. So the question of how the model gets there is just as important as the model.</p>
<p>Google Play has three ways of delivery. With &ldquo;install time&rdquo; the model comes along with the app. It is there from the first moment, and the download becomes larger. With &ldquo;fast follow&rdquo; the app comes first, and directly afterwards the model is loaded in the background. With &ldquo;on demand&rdquo; it only comes when somebody really opens the feature.</p>
{run('delivery')}
<p>The program gives a recommendation for each size. 8 megabytes: just include it, nobody notices. 300: right after installing. 900: only for those who want it. 2,400 is too large for one packet, since the limit is 1.5 gigabytes, so it has to be divided or made smaller. And for more than 200 megabytes without Wi-Fi the user has to agree.</p>
<p>Think of the moment in between, too. Somebody opens the feature, and the model is not there yet. What do they see? A good app says, &ldquo;Downloading, 40 of 300 megabytes, you can go on using everything else.&rdquo; A bad one shows a turning wheel. Or it crashes, because nobody had thought of this case.</p>
''', kw=['LiteRT Android', 'Maven', 'GPU delegate', 'NPU', 'NNAPI deprecated', 'Gemini Nano', 'ML Kit GenAI', 'AICore', 'Play for On-device AI', 'AI packs', 'device targeting'])

K.lesson('ios', 'iOS: Core ML and Apple Foundation Models', f'''
<h3>The same with Apple</h3>
<p>On the iPhone it is similar, with different names. Here too you first ask: does it already exist?</p>
<p>For pictures, text recognition and speech Apple has ready made functions. And since iOS 26 every app may use Apple&rsquo;s own language model, with about 3 billion parameters. It is on the telephone anyway, it costs nothing, and it works without internet. This is called the Foundation Models framework.</p>
{show('Tips.swift', SWIFT, {1: 'The framework from iOS 26.', 3: 'A session keeps the conversation.', 4: 'Runs on the device, no network needed.'}, lang='swift')}
<p>The program is so short that one hardly believes it. A session is opened and asked a question, and the answer comes from the telephone itself.</p>
<p>Two abilities are particularly practical. The first: you can demand the answer in a fixed form. You say, &ldquo;I need a title, a date and a list of ingredients,&rdquo; and you do not get a text in which you have to search, but these three fields filled in. The second: the model may ask your app. If somebody asks, &ldquo;What have I got on tomorrow?&rdquo;, then it cannot know. But it can say, &ldquo;Give me the calendar,&rdquo; your app gives it the entries, and it formulates the answer.</p>
{table(['Need', 'Apple tool'], [
    ['Your own vision or audio model', 'Core ML with a .mlpackage made by coremltools'],
    ['A PyTorch model through one export', 'ExecuTorch with the Core ML or MPS backend'],
    ['Text features without shipping a model', 'Foundation Models framework'],
    ['Large model files after install', 'Background Assets downloads'],
    ['Measure on device', 'Xcode Core ML performance reports and Instruments']])}
<p>If you have a model of your own, it goes into Core ML. You drag the file into Xcode, and a class appears that you can use like any other. Core ML decides for each layer who calculates it. You can set limits, for example &ldquo;please not the graphics card&rdquo;, if a game is running at the same time that needs it.</p>
<p>And there is a tool that you should try on the first day: the performance report in Xcode. You choose the model and a connected iPhone, and it tells you how long each layer took and on which chip. So you see at once if something is running on the slow processor by mistake.</p>
''', kw=['Core ML', '.mlpackage', 'compute units', 'Neural Engine', 'Foundation Models framework', 'guided generation', 'tool calling', 'iOS 26', 'Background Assets'])

K.lesson('pipeline', 'The whole pipeline, not just the model', f'''
<h3>The restaurant and its slowest waiter</h3>
<p>In a restaurant the cook is marvellous. A dish is ready in three minutes. Yet the guests wait for twenty. Somebody looks closer: the orders lie on the counter for eight minutes, and the finished plates for nine. The cook was never the problem.</p>
<p>With a camera function it is the same. The model is only one station of several. First comes the picture from the camera. It has to be made smaller and brought into the right form. Then the model. After that the numbers have to be turned into frames and names. And then somebody has to draw it. All of this in 33 milliseconds, for then the next picture comes.</p>
{viz('eamobile')}
<p>Go through the stations. Camera 1, resizing 6, model 16, evaluating 2, drawing 4. Together 29 of 33.3 milliseconds. It fits, just. Now look at the resizing: 6 milliseconds, more than a third of what the model needs. If the graphics card does this instead of the processor, it is much faster. Set it in the animation. Then choose 60 pictures per second, with only 16.7 milliseconds, and try to find a combination that fits.</p>
{run('frame')}
<p>The program compares three versions. With float32 on the processor it is 51 milliseconds. This does not mean &ldquo;a little too slow&rdquo;. It means 20 instead of 30 pictures per second, and people see that it jerks. With int8 it is 25, and with the NPU 13.5. In this last case the model needs only 4.5 milliseconds and everything else together 9. Now it would be pointless to make the model even faster. The remaining time is elsewhere.</p>
<p>This is an important lesson. After each improvement look again at which station is now the slowest.</p>
<h3>If it does not fit after all</h3>
<p>Then do not let the pictures pile up. If each picture needs 40 milliseconds and a new one comes every 33, then after 10 seconds you are more than two seconds behind. The frame is then drawn where the ball was two seconds ago. It is better to skip pictures: always take the newest and throw the others away.</p>
<p>You also do not have to ask the model for each picture. A face does not jump. Ask every third picture, and in between move the frame along with a simple calculation. This costs almost nothing, and nobody notices.</p>
<p>And let the model run in the background, never on the thread that draws the screen. For otherwise the entire telephone seems frozen, although it is only 20 milliseconds.</p>
{gotcha('Testing only on the newest phone in the office. Most users have mid range or older phones. Pick a slow reference phone, set your frame budget on it, and fall back to a smaller model or a lower frame rate when needed.')}
''', kw=['camera pipeline', 'frame budget', 'pre processing', 'post processing', 'dropping frames', 'threads', 'reference device'])

K.lesson('ship', 'Shipping and updating models safely', f'''
<h3>The day after</h3>
<p>The app is in the store. Now you believe that you are finished. In reality it is only beginning, since in three months you will have a better model.</p>
<p>An app can only be changed by an update, and many people do not install these for weeks. A model is a file. It can be exchanged without a new version of the app. This is practical and dangerous. Imagine that a broken file reaches 200,000 telephones.</p>
{steps('A safe model update', [
    'Ship the app with a small working model, or none if a fallback exists.',
    'Download the new model in the background on Wi-Fi.',
    'Check its hash or signature, then run a few test inputs.',
    'Switch over on the next start. Keep the old model for one version.',
    'Watch speed, crashes and accuracy signals after the switch.'])}
<p>Each step protects you from a certain accident. Step one: if the download fails, there is still something that works. Step two: nobody pays for 300 megabytes of mobile data because of you. Step three: the hash is a fingerprint of the file. If only one bit is different, it is a different fingerprint. So you notice half downloads and manipulated files. The test inputs show that the model really runs on this telephone and gives the right answer. Step four: if something goes wrong all the same, the old one is still there, and it is possible to go back at once.</p>
<h3>What you should observe</h3>
<p>After the change four numbers tell you whether everything is all right. How long does it take in the median and with the slowest 5 per cent? How often does the app crash, compared with before? How often does the emergency solution step in? And a sign of quality from real life: how often do people correct the result?</p>
<p>You do not need any pictures or texts for this from your users. Numbers are enough. Say so in your privacy notice as well. &ldquo;Your photos stay on the device. We only count how long it takes.&rdquo; This is a sentence that creates trust, provided that it is true.</p>
<p>One word about secrecy. You can encrypt a model on the telephone. This stops the curious. It does not stop anyone who really wants to have it, since the telephone has to decrypt it in order to use it. So do not put anything into it that must never become known.</p>
{see('edge-ai', 'ea-mlops', 'Edge MLOps', 'Production and careers 2.1 covers fleets, rollouts and monitoring for models on devices.')}
''', kw=['model update', 'versioning', 'hash check', 'rollback', 'model encryption', 'monitoring'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Run a sample app with an on device model.</p>',
    '<p>Add your own model with LiteRT, Core ML or ExecuTorch, and measure it.</p>',
    '<p>AI packs and device targeting, NPU backends, frame budgets on reference devices, safe model updates.</p>',
    '<p>On device SDKs and system AI services for whole platforms.</p>')}
{grow('Run a sample.', 'Ship to real users.', 'Build the platform.')}
{deep('why the foreground rule exists', '<p>Running a model uses a lot of power. Phone makers limit heavy AI work in the background so that one app cannot drain the battery or make the phone hot while it sits in your pocket. That is why some system AI services only answer while your app is on screen.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;It runs smoothly on my telephone, so it is finished.&rdquo; You have the newest device, it is cool, it is charged, and nothing else is running. Your user has a four year old one with 15 per cent of battery in the sun on the beach. Test there.</p>
''', kw=['beginner', 'expert', 'background limits', 'battery'])

K.lesson('recap', 'Chapter summary', f'''
<p>Plan a function that recognises plants with the camera. Set down three things: does it run on every picture or only when a button is pressed? How large may the model be, and how does it get onto the telephone? What happens if the device is too weak? Then set the animation to your values and see whether it fits into the budget. If you have an answer to all three, you have planned better than many teams do.</p>
{recap([
    '<b>Why on the phone</b>: instant, offline, private, no server cost per request.',
    '<b>Android</b>: LiteRT from Maven with GPU or NPU acceleration, ExecuTorch or ONNX Runtime, Gemini Nano via ML Kit GenAI. NNAPI is deprecated.',
    '<b>Delivery</b>: Play for On-device AI packs up to 1.5 GB, install time, fast follow or on demand, targeted by chip or RAM.',
    '<b>iOS</b>: Core ML with compute units, Foundation Models framework (iOS 26, about 3B parameters, guided generation, tools).',
    '<b>Pipeline</b>: budget the whole frame, test on a slow reference phone, update models safely.'],
    'Deploying on devices 1.2: running language models locally.')}
{files('Two tasks: the frame budget and choosing a delivery mode.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A good reason to run a model on the phone is', ['It is always more accurate', 'It works offline and keeps data on the device', 'Phones have more memory than servers', 'It needs no testing'], 1, 'Offline and private.', 'Also instant.')
K.quiz('e', 'Apple’s built in runtime for models in apps is', ['LiteRT', 'Core ML', 'TensorRT', 'OpenVINO'], 1, 'Apple.', 'Core ML.')
K.quiz('e', 'At 30 frames per second, one frame has about', ['3.3 ms', '33 ms', '300 ms', '1 s'], 1, '1000 / 30.', 'About 33 ms.')
K.quiz('m', 'Which Android API was deprecated in Android 15?', ['LiteRT', 'NNAPI', 'ML Kit', 'Camera2'], 1, 'Old accelerator API.', 'Use runtime GPU and NPU paths.')
K.quiz('m', 'An AI pack in Play for On-device AI can be up to', ['15 MB', '150 MB', '1.5 GB', '15 GB'], 2, 'Compressed size.', '1.5 GB per pack.')
K.quiz('m', 'Which delivery mode downloads only when a user opens the feature?', ['install-time', 'fast-follow', 'on-demand', 'none'], 2, 'On request.', 'Saves space for others.')
K.quiz('m', 'The Foundation Models framework gives apps', ['A cloud API key', 'Apple’s on device language model of about 3B parameters, free and offline', 'A GPU', 'A training service'], 1, 'iOS 26.', 'Guided generation and tools.')
K.quiz('h', 'The model takes 4.5 ms but the frame still misses its budget. Look at', ['Only the model', 'Resizing, copying pixels, post processing and drawing', 'The app icon', 'The opset'], 1, 'Whole pipeline.', 'Pre and post processing count.')
K.quiz('h', 'Why keep the old model after downloading a new one?', ['To use more space', 'To roll back if the new one fails checks or behaves badly', 'Required by Play', 'For training'], 1, 'Rollback.', 'Safe updates.')
K.quiz('h', 'Gemini Nano through ML Kit GenAI runs', ['In your app process with your own weights', 'In the AICore system service, while your app is in the foreground', 'In the cloud', 'Only on iOS'], 1, 'System service.', 'Foreground only.')
K.quiz('x', 'Interview: design an offline plant disease detector app for farmers with mid range Android phones.', ['A cloud API', 'A small int8 MobileNet class model in LiteRT with GPU or NPU acceleration, shipped install time, pre processing on the GPU, tested on a slow reference phone, with confidence thresholds and a way to send uncertain photos later when online', 'A 7B language model', 'Only the newest phones'], 1, 'Small, offline, tested on real phones.', 'With a later sync for hard cases.')

K.calc('e', 'Frame budget at 30 fps in ms? (1 decimal)', '33.3', '1000 / 30.', ['1000 ms per second.', '30 frames.', eq('33.3 ms')], check=33.33, tol=0.05)
K.calc('e', 'Pre 3 ms, model 16 ms, post 2 ms, draw 4 ms. Total?', '25', 'Add.', ['3 + 16 = 19.', '19 + 2 + 4.', eq('25 ms')], check=25)
K.calc('m', 'With a total of 25 ms, how many frames per second at most?', '40', '1000 / 25.', ['One frame per 25 ms.', '1000 / 25.', eq('40 frames per second')], check=40)
K.calc('m', 'Float32 model 42 ms, other steps 9 ms. Frames per second? (round down)', '19', '1000 / 51.', ['Total 51 ms.', '1000 / 51 = 19.6.', eq('19 whole frames per second')], check=19)
K.calc('h', 'A 600 MB model on a 25 Mbit/s mobile link. Download time in seconds?', '192', '600 &times; 8 / 25.', ['4800 megabits.', 'Divide by 25.', eq('192 seconds, so ask before downloading on mobile data')], check=192)
K.calc('h', 'An app with 2,000,000 users. Each makes 20 requests a day. A server costs 0.0002 dollars per request. Daily server cost avoided by running on device?', '8000', '2e6 &times; 20 &times; 0.0002.', ['40,000,000 requests.', '&times; 0.0002.', eq('8,000 dollars a day')], check=8000)

K.assign('fits', 'e', 'Does the frame fit?',
         '<p>Write <code>fits(fps, steps)</code> where steps is a list of milliseconds. Return True if their sum is at most 1000 / fps.</p>',
         '''
def fits(fps, steps):
    # your code here
    pass
''', [('fits(30, [3, 16, 2, 4])', True), ('fits(30, [3, 42, 2, 4])', False), ('fits(60, [16.7])', False)],
         '''
def fits(fps, steps):
    return sum(steps) <= 1000 / fps
''', 'Sum and compare.', '<p>Every camera feature starts with this check.</p>')
K.assign('mode', 'm', 'Pick a delivery mode',
         '<p>Write <code>mode(mb, at_launch, few_users)</code> returning "split" if mb is over 1500, else "install-time" if at_launch, else "on-demand" if few_users, else "fast-follow".</p>',
         '''
def mode(mb, at_launch, few_users):
    # your code here
    pass
''', [('mode(8, True, False)', 'install-time'), ('mode(900, False, True)', 'on-demand'), ('mode(300, False, False)', 'fast-follow'), ('mode(2400, True, True)', 'split')],
         '''
def mode(mb, at_launch, few_users):
    if mb > 1500:
        return "split"
    if at_launch:
        return "install-time"
    if few_users:
        return "on-demand"
    return "fast-follow"
''', 'Check size first.', '<p>The order of the checks matters.</p>')

K.must('Why', 'Instant, offline, private, no cost per request. Test on a slow reference phone.')
K.must('Android', 'LiteRT (Maven com.google.ai.edge.litert) with GPU or NPU, ExecuTorch, ONNX Runtime. NNAPI deprecated in Android 15. Gemini Nano via ML Kit GenAI and AICore.')
K.must('Delivery', 'Play for On-device AI: AI packs up to 1.5 GB, install-time, fast-follow, on-demand, device targeting. Consent above 200 MB off Wi-Fi.')
K.must('iOS', 'Core ML .mlpackage with compute units. Foundation Models framework (iOS 26): about 3B on device model, guided generation, tool calling.')
K.must('Pipeline', 'Budget pre processing, model, post processing and drawing. 33 ms at 30 fps. Safe updates with hash checks and rollback.')

T = K.topic(
    slug='ea-mobile', topic='ea-mobile', step=(1, 'Phones and local language models', 'ea-d1', 'Apps on Android and iOS, and chat models on your own laptop or phone.', 'Deploying on devices'),
    title='Android and iOS: putting models inside apps', short='Android and iOS apps', badge='1.1', minutes=55,
    lead='Ship models in phone apps: LiteRT, ExecuTorch and ONNX Runtime on Android with GPU and NPU paths, Gemini Nano through ML Kit, Play for On-device AI delivery, Core ML and Apple’s Foundation Models framework on iOS, whole pipeline frame budgets, and safe model updates.',
    desc='mobile AI, Android, iOS, LiteRT, Maven, GPU delegate, NPU, NNAPI, Gemini Nano, ML Kit GenAI, AICore, Play for On-device AI, AI packs, Core ML, mlpackage, Foundation Models framework, frame budget, model update',
    summary='LiteRT, Play AI packs, Core ML, Foundation Models and frame budgets.',
    keywords=['Android', 'iOS', 'Core ML', 'Play for On-device AI'],
    recap='<p>Pick the runtime or system model per platform, deliver big models with AI packs or background downloads, budget the whole frame on a slow phone, and update models with checks and rollback.</p>',
    added='2026-12-08')
