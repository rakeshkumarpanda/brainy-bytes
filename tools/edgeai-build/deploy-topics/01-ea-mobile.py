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
{talk('Your phone already runs dozens of models every day: the keyboard that guesses your next word, the camera that finds faces, the photo app that searches for dogs, live captions on videos. They run on the phone because the answer must be instant, it must work in a tunnel without signal, and your photos and messages should not leave the device. As an app developer you get the same power. You put a small model in your app, a runtime runs it on the phone’s CPU, GPU or NPU, and the phone maker’s own AI services add ready made features.')}
{wwh('On device AI in apps means the model runs in your Android or iOS app instead of on a server.',
     'Instant answers, offline use, privacy, and no server bill per request.',
     'Choose a runtime (LiteRT, ExecuTorch, ONNX Runtime, Core ML) or a system AI service (Gemini Nano, Apple Foundation Models), ship the model, and keep the whole frame or request within budget.')}
{budget([
    ['Mid range Android phone', 'CPU cores, a GPU, often an NPU', 'Apps get a few GB at most', 'A few watts, heats up quickly', 'int8 vision models, small speech models'],
    ['Flagship Android or iPhone', 'Strong NPU (tens of TOPS)', '8 to 16 GB shared', 'Same battery, better cooling', '2B to 4B language models at 4 bits'],
    ['Older phone', 'CPU only in practice', 'Little free memory', 'Small battery', 'Tiny int8 models, or a cloud fallback']])}
''', kw=['on device AI', 'mobile app', 'Android', 'iOS', 'offline', 'privacy'])

K.lesson('android', 'Android: LiteRT, system models and delivery', f'''
{talk('On Android, the most common path is LiteRT. You add the library from Maven, put the .tflite model in the app or download it, and run it with an accelerator option for the GPU or NPU. ExecuTorch and ONNX Runtime have Android packages too, with Qualcomm, MediaTek and Samsung NPU backends. NNAPI, the old Android way to reach accelerators, was deprecated in Android 15, so new apps should use the runtimes’ own GPU and NPU paths. For text features, some phones have Gemini Nano built in, reached through the ML Kit GenAI APIs, which run in a system service called AICore while your app is in the foreground.')}
{show('build.gradle.kts', ANDROID, {3: 'The core runtime. The LiteRT guide writes the version as 2.X.Y.', 4: 'GPU acceleration for faster, cooler runs.', 5: 'The API to set GPU options.'}, lang='kotlin')}
{talk('Models can be large, so Google Play has Play for On-device AI, still in beta. You put models in AI packs inside your app bundle, up to 1.5 GB each. Install time packs arrive with the app, fast follow packs download in the background right after, and on demand packs download only when a user opens the feature. You can even send a different model to different chips or memory sizes. Downloads over 200 MB outside Wi-Fi need the user’s consent.')}
{run('delivery')}
''', kw=['LiteRT Android', 'Maven', 'GPU delegate', 'NPU', 'NNAPI deprecated', 'Gemini Nano', 'ML Kit GenAI', 'AICore', 'Play for On-device AI', 'AI packs', 'device targeting'])

K.lesson('ios', 'iOS: Core ML and Apple Foundation Models', f'''
{talk('On iPhone and iPad, Core ML is the built in runtime. You add a .mlpackage to Xcode, it makes a Swift class for you, and Core ML decides layer by layer whether the Neural Engine, GPU or CPU runs it. You can limit it with compute units, for example to keep the GPU free for a game. Since iOS 26, the Foundation Models framework gives every app free access to Apple’s own on device language model of about 3 billion parameters. It runs offline, and it supports guided generation, which fills a Swift type you define, and tool calling, which lets the model ask your app for facts.')}
{show('Tips.swift', SWIFT, {1: 'The framework from iOS 26.', 3: 'A session keeps the conversation.', 4: 'Runs on the device, no network needed.'}, lang='swift')}
{table(['Need', 'Apple tool'], [
    ['Your own vision or audio model', 'Core ML with a .mlpackage made by coremltools'],
    ['A PyTorch model through one export', 'ExecuTorch with the Core ML or MPS backend'],
    ['Text features without shipping a model', 'Foundation Models framework'],
    ['Large model files after install', 'Background Assets downloads'],
    ['Measure on device', 'Xcode Core ML performance reports and Instruments']])}
''', kw=['Core ML', '.mlpackage', 'compute units', 'Neural Engine', 'Foundation Models framework', 'guided generation', 'tool calling', 'iOS 26', 'Background Assets'])

K.lesson('pipeline', 'The whole pipeline, not just the model', f'''
{talk('A camera feature is a chain: grab the frame, resize and normalise it, run the model, turn the output into boxes or labels, and draw them. At 30 frames per second all of that must fit in about 33 milliseconds, and the phone also has to show the camera preview. Teams often speed up the model and forget that resizing on the CPU or copying pixels takes just as long. Keep the image on the GPU when you can, run the model on a separate thread, and drop frames rather than queue them when the model is busy.')}
{viz('eamobile')}
{run('frame')}
{gotcha('Testing only on the newest phone in the office. Most users have mid range or older phones. Pick a slow reference phone, set your frame budget on it, and fall back to a smaller model or a lower frame rate when needed.')}
''', kw=['camera pipeline', 'frame budget', 'pre processing', 'post processing', 'dropping frames', 'threads', 'reference device'])

K.lesson('ship', 'Shipping and updating models safely', f'''
{talk('Once the app is out, models still change. Keep the model version next to the app version and check it at load time. Download new models in the background, check a hash of the file before using it, and keep the old one until the new one passes. Watch battery and heat in your crash and performance reports, and log how often the slow path or the cloud fallback is used. If the model must stay secret, Core ML can encrypt it, but remember that anything on a phone can in the end be read by a determined attacker.')}
{steps('A safe model update', [
    'Ship the app with a small working model, or none if a fallback exists.',
    'Download the new model in the background on Wi-Fi.',
    'Check its hash or signature, then run a few test inputs.',
    'Switch over on the next start. Keep the old model for one version.',
    'Watch speed, crashes and accuracy signals after the switch.'])}
{see('edge-ai', 'ea-mlops', 'Edge MLOps', 'Production and careers 2.1 covers fleets, rollouts and monitoring for models on devices.')}
''', kw=['model update', 'versioning', 'hash check', 'rollback', 'model encryption', 'monitoring'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner runs a sample app with a ready model. A student adds their own model with LiteRT or Core ML. A professional ships to many phones with the right delivery, GPU and NPU paths, budgets and fallbacks. An expert builds the SDKs and system services that other apps use.')}
{ladder(
    '<p>Run a sample app with an on device model.</p>',
    '<p>Add your own model with LiteRT, Core ML or ExecuTorch, and measure it.</p>',
    '<p>AI packs and device targeting, NPU backends, frame budgets on reference devices, safe model updates.</p>',
    '<p>On device SDKs and system AI services for whole platforms.</p>')}
{grow('Run a sample.', 'Ship to real users.', 'Build the platform.')}
{deep('why the foreground rule exists', '<p>Running a model uses a lot of power. Phone makers limit heavy AI work in the background so that one app cannot drain the battery or make the phone hot while it sits in your pocket. That is why some system AI services only answer while your app is on screen.</p>')}
''', kw=['beginner', 'expert', 'background limits', 'battery'])

K.lesson('recap', 'Chapter summary', f'''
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
