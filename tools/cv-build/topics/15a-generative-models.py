# Chapter 8.2: making new images. Autoencoders and VAEs, GANs and mode collapse, diffusion (forward noise, reverse
# denoising, noise schedules), latent diffusion and Stable Diffusion, classifier free guidance, image editing
# (img2img, inpainting, ControlNet, LoRA, DreamBooth), deepfakes and provenance (C2PA, SynthID, EU AI Act Article 50).
# Sources: Kingma and Welling 2013 (VAE, arXiv 1312.6114), Goodfellow et al. 2014 (GAN), Karras et al. 2019 (StyleGAN),
# Ho, Jain and Abbeel 2020 (DDPM, linear beta 1e-4 to 0.02, T = 1000), Nichol and Dhariwal 2021 (cosine schedule),
# Song et al. 2020 (DDIM), Rombach et al. CVPR 2022 (latent diffusion), Ho and Salimans 2022 (classifier free guidance),
# Zhang et al. 2023 (ControlNet), Hu et al. 2021 (LoRA), Ruiz et al. 2022 (DreamBooth),
# pypi.org/project/diffusers (0.43.0, 12 November 2026, quickstart code), huggingface.co/docs/diffusers img2img guide,
# cfodive.com and scmp.com on the Arup deepfake case (2024), deepmind.google SynthID post (29 August 2023),
# blog.google SynthID Detector post (20 May 2025), spec.c2pa.org C2PA technical specification,
# artificialintelligenceact.eu/article/50.
from cvkit import Kit, fx, fxs, frac, sqrt, mat, ladder, scene, note, deep, table, steps, code, viz, eq, setup, lab, local

K = Kit()

K.code('vaekl', r'''
# The VAE trick in one dimension: sample with the reparameterisation trick and measure the KL term
import random
from math import log

mu = float(input("Encoder mean mu (try 1.0): "))
sigma = float(input("Encoder spread sigma (try 0.5): "))
random.seed(1)

samples = [mu + sigma * random.gauss(0, 1) for _ in range(5)]     # z = mu + sigma * eps
print("five samples of z:", [round(s, 3) for s in samples])

kl = 0.5 * (mu * mu + sigma * sigma - 1 - log(sigma * sigma))     # distance from the standard normal N(0, 1)
print("KL to N(0, 1) =", round(kl, 4))
print("KL is 0 only when mu = 0 and sigma = 1")
''', stdin='1.0\n0.5\n')

K.code('schedule', r'''
# The DDPM linear noise schedule: how much of the picture is left at each step
T = int(input("Total steps T (try 1000): "))
beta_start, beta_end = 0.0001, 0.02

abar = 1.0
table = {}
for t in range(1, T + 1):
    beta = beta_start + (beta_end - beta_start) * (t - 1) / (T - 1)
    abar *= 1 - beta
    table[t] = abar

for t in (1, T // 10, T // 4, T // 2, 3 * T // 4, T):
    a = table[t]
    print(f"t = {t:4d}  abar = {a:.5f}  keep sqrt(abar) = {a ** 0.5:.3f} of the picture, noise weight {(1 - a) ** 0.5:.3f}")
''', stdin='1000\n', long=True)

K.code('noisepixel', r'''
# Forward noising of one pixel in a single jump, and how the denoiser gets the pixel back
from math import sqrt
import random

x0 = 0.8                                  # a bright pixel, images are scaled to the range -1 to 1
abar = float(input("abar at this step (try 0.5): "))
random.seed(7)
eps = random.gauss(0, 1)                  # the noise that was added

xt = sqrt(abar) * x0 + sqrt(1 - abar) * eps
print("noise eps =", round(eps, 4), " noisy pixel x_t =", round(xt, 4))

for guess in (eps, eps + 0.2):           # a perfect noise guess, then a slightly wrong one
    x0_hat = (xt - sqrt(1 - abar) * guess) / sqrt(abar)
    print("noise guess", round(guess, 4), "-> recovered pixel", round(x0_hat, 4))
''', stdin='0.5\n')

K.code('cfg', r'''
# Classifier free guidance on a tiny 3 number noise prediction
e_empty = [0.20, -0.10, 0.40]            # the network's noise guess with an empty prompt
e_text = [0.35, -0.05, 0.10]             # the guess with the prompt "a red bus in the rain"
w = float(input("Guidance scale w (try 7.5): "))

e = [u + w * (c - u) for u, c in zip(e_empty, e_text)]
print("difference (text - empty):", [round(c - u, 3) for u, c in zip(e_empty, e_text)])
print("guided noise:", [round(v, 3) for v in e])
print("w = 0 gives the empty guess, w = 1 gives the text guess")
''', stdin='7.5\n')

L_SD = r'''
# Text to image with Hugging Face diffusers (pip install diffusers transformers accelerate torch), checked December 2026
from diffusers import DiffusionPipeline
import torch

pipeline = DiffusionPipeline.from_pretrained("stable-diffusion-v1-5/stable-diffusion-v1-5", dtype=torch.float16)
pipeline.to("cuda")                                     # an NVIDIA GPU, or "mps" on an Apple silicon Mac
image = pipeline(
    "a red double decker bus in the rain, photo",
    num_inference_steps=30,                             # fewer steps are faster, more can add detail
    guidance_scale=7.5,                                 # classifier free guidance w
    generator=torch.Generator("cuda").manual_seed(42),  # the same seed gives the same picture
).images[0]
image.save("bus.png")
'''

L_LOOP = r'''
# The denoising loop by hand, from the diffusers quickstart: a small DDPM model trained on cat photos
from diffusers import DDPMScheduler, UNet2DModel
from PIL import Image
import torch

scheduler = DDPMScheduler.from_pretrained("google/ddpm-cat-256")
model = UNet2DModel.from_pretrained("google/ddpm-cat-256").to("cuda")
scheduler.set_timesteps(50)

sample_size = model.config.sample_size
noise = torch.randn((1, 3, sample_size, sample_size), device="cuda")
input = noise

for t in scheduler.timesteps:
    with torch.no_grad():
        noisy_residual = model(input, t).sample                       # the network's guess of the noise
        prev_noisy_sample = scheduler.step(noisy_residual, t, input).prev_sample
        input = prev_noisy_sample

image = (input / 2 + 0.5).clamp(0, 1)
image = image.cpu().permute(0, 2, 3, 1).numpy()[0]
image = Image.fromarray((image * 255).round().astype("uint8"))
image.save("cat.png")
'''

L_IMG2IMG = r'''
# Image to image: start from your own picture instead of pure noise (diffusers img2img guide)
import torch
from diffusers import AutoPipelineForImage2Image
from diffusers.utils import load_image

pipeline = AutoPipelineForImage2Image.from_pretrained(
    "stable-diffusion-v1-5/stable-diffusion-v1-5", dtype=torch.float16, variant="fp16", use_safetensors=True
)
pipeline.enable_model_cpu_offload()

url = "https://huggingface.co/datasets/huggingface/documentation-images/resolve/main/diffusers/img2img-init.png"
init_image = load_image(url)
prompt = "Astronaut in a jungle, cold color palette, muted colors, detailed, 8k"
image = pipeline(prompt, image=init_image, strength=0.8).images[0]   # 0 keeps the photo, 1 almost ignores it
image.save("jungle.png")
'''

K.lesson('autoenc', 'Autoencoders and VAEs: squeeze, then rebuild', f'''
<p>Until now, our networks looked at images and said something about them. A <b>generative model</b> does the opposite: it makes new images that look like they came from the same world as the training photos. Your phone\'s photo app uses this when it removes a person from the background, and so do apps that turn a selfie into a cartoon.</p>
<h3>Autoencoders</h3>
<p>An <b>autoencoder</b> has two halves. The <b>encoder</b> squeezes an image into a short list of numbers, the <b>latent code</b>. The <b>decoder</b> tries to rebuild the image from that code. Training simply asks for the rebuilt image to match the input. Because the code is much smaller than the image, the network must learn what matters: shapes, colours, where things are. It is like describing a friend\'s face over the phone in ten words so that someone can draw it.</p>
<p>A plain autoencoder is good at compressing, but bad at making new images. If you pick a random latent code, the decoder often makes nonsense, because the codes of real images are scattered with big empty gaps between them.</p>
<h3>Variational autoencoders (VAE)</h3>
<p>The <b>VAE</b> (Kingma and Welling, 2013) fixes the gaps. The encoder outputs not one code but a small cloud: a mean μ and a spread σ for each number. Training samples a code from that cloud and decodes it, so nearby codes must all decode to similar images. A second loss term, the <b>KL divergence</b>, gently pulls every cloud toward a standard bell curve centred on 0. After training, you can draw a random code from that bell curve and decode it into a new image.</p>
{fxs(
    fx('Reparameterisation trick', '<i>z</i> = μ + σ · ε, &nbsp; ε ~ N(0, 1)', 'The randomness is moved into ε, so gradients can flow through μ and σ back into the encoder.', key=True),
    fx('VAE loss (to minimise)', '<i>L</i> = ‖<i>x</i> − <i>x̂</i>‖² + KL(N(μ, σ²) ‖ N(0, 1))', 'Rebuild well, and keep the codes close to a simple bell curve. In one dimension KL = ½(μ² + σ² − 1 − ln σ²).', key=True))}
{code('vaekl')}
{table(['', 'Autoencoder', 'VAE'], [
    ['Latent code', 'One point per image', 'A small cloud (μ, σ) per image'],
    ['Random code gives', 'Often nonsense', 'A plausible new image'],
    ['Typical weakness', 'Cannot sample', 'Blurry results, because averaging many possible images looks soft'],
    ['Where you meet it today', 'Denoising, compression, anomaly detection', 'The image compressor inside Stable Diffusion']])}
{note('The VAE matters most today as a helper. Stable Diffusion runs its diffusion process inside the small latent space of a VAE and uses the VAE decoder at the very end to turn latents back into pixels.', 'tip')}
''', kw=['generative model', 'autoencoder', 'encoder', 'decoder', 'latent code', 'VAE', 'variational autoencoder', 'reparameterisation trick', 'KL divergence', 'ELBO', 'blurry samples'])

K.lesson('gans', 'GANs: a forger and a detective', f'''
<p>A <b>generative adversarial network</b> (GAN, Goodfellow and colleagues, 2014) trains two networks against each other. The <b>generator</b> takes random numbers and makes a fake image. The <b>discriminator</b> looks at an image and says real or fake. The generator wins when the discriminator is fooled. It is like a forger and a bank note inspector: each gets better because the other does.</p>
{fx('The GAN game', 'min<sub><i>G</i></sub> max<sub><i>D</i></sub> E<sub><i>x</i></sub>[log <i>D</i>(<i>x</i>)] + E<sub><i>z</i></sub>[log(1 − <i>D</i>(<i>G</i>(<i>z</i>)))]', '<i>D</i>(<i>x</i>) is the probability that <i>x</i> is real. At the ideal end point the fakes match the real data and the best possible <i>D</i> outputs 0.5 everywhere.', key=True)}
<p>GANs made the first truly photo real faces. NVIDIA\'s <b>StyleGAN</b> (Karras and colleagues, 2019) produced faces of people who do not exist, sharp enough to fool most people, and fast, because a GAN makes an image in a single pass of the generator.</p>
<h3>Why GANs are hard to train</h3>
<ul>
<li><b>Mode collapse</b>. The generator finds one kind of image that fools the judge and keeps making it. Asked for digits 0 to 9, it might only ever draw a perfect 1. Each fake looks fine, but the variety is gone.</li>
<li><b>Balance</b>. If the discriminator becomes too good too fast, its answers give the generator almost no useful signal. If it is too weak, the generator learns nothing.</li>
<li><b>No simple progress number</b>. The two losses go up and down against each other, so you judge progress by looking at samples or with a score such as FID.</li>
</ul>
{viz('ganmode')}
{fx('FID (Fréchet Inception Distance)', 'FID = ‖μ<sub>r</sub> − μ<sub>g</sub>‖² + Tr(Σ<sub>r</sub> + Σ<sub>g</sub> − 2(Σ<sub>r</sub>Σ<sub>g</sub>)<sup>½</sup>)', 'Feature means μ and covariances Σ of real (r) and generated (g) images from an Inception network. Lower is better. A collapsed generator gets a bad FID because its spread Σ<sub>g</sub> is too small.', key=True)}
{deep('GANs are not gone', '<p>Diffusion models took over text to image, but GAN ideas live on. Many fast super resolution and image restoration models use an adversarial loss to make textures look sharp. Some recent methods distil a slow diffusion model into a one or few step generator with a GAN style discriminator, to get diffusion quality at GAN speed.</p>')}
''', kw=['GAN', 'generative adversarial network', 'generator', 'discriminator', 'minimax', 'mode collapse', 'StyleGAN', 'FID', 'Frechet Inception Distance', 'adversarial loss'])

K.lesson('diffusion', 'Diffusion: learn to remove noise', f'''
<p>Drop some ink into a glass of water and it spreads until the water is evenly grey. That is diffusion, and it is easy. Running it backwards, from grey water back to a neat drop, looks impossible. <b>Diffusion models</b> learn to do exactly that backwards step for images: from pure noise back to a picture.</p>
<h3>The forward process: add noise</h3>
<p>Take a training image <i>x</i><sub>0</sub>. At every step <i>t</i> add a tiny bit of random noise, with an amount β<sub><i>t</i></sub> set by a <b>noise schedule</b>. After many steps, often <i>T</i> = 1000, nothing of the picture is left. No learning happens here, it is just arithmetic. A neat property means any step can be reached in one jump.</p>
{fxs(
    fx('One jump to step t', '<i>x</i><sub><i>t</i></sub> = √ᾱ<sub><i>t</i></sub> <i>x</i><sub>0</sub> + √(1 − ᾱ<sub><i>t</i></sub>) ε', 'ε is fresh random noise. ᾱ<sub><i>t</i></sub> = Π<sub><i>s</i>≤<i>t</i></sub> (1 − β<sub><i>s</i></sub>) falls from 1 toward 0.', key=True),
    fx('DDPM linear schedule', 'β<sub><i>t</i></sub> rises linearly from 0.0001 to 0.02, <i>T</i> = 1000', 'From Ho, Jain and Abbeel (2020). The cosine schedule of Nichol and Dhariwal (2021) keeps more of the picture in the middle steps.', key=True))}
{viz('fwdnoise')}
{code('schedule')}
<h3>The network: guess the noise</h3>
<p>Training is surprisingly simple. Take a real image, pick a random step <i>t</i>, make the noisy <i>x</i><sub><i>t</i></sub> with known noise ε, and ask a network (usually a U-Net, or a transformer in newer models) to predict that ε. The loss is the squared difference between the true noise and the guess. Repeat for millions of images and random steps.</p>
{fx('Training loss', '<i>L</i> = ‖ε − ε<sub>θ</sub>(<i>x</i><sub><i>t</i></sub>, <i>t</i>)‖²', 'If the network knows the noise, it also knows the clean image: <i>x̂</i><sub>0</sub> = (<i>x</i><sub><i>t</i></sub> − √(1 − ᾱ<sub><i>t</i></sub>) ε<sub>θ</sub>) ÷ √ᾱ<sub><i>t</i></sub>.', key=True)}
{code('noisepixel')}
<h3>The reverse process: sample</h3>
<p>To make a new image, start from pure random noise. At each step, the network guesses the noise, the sampler removes part of it, and moves to a slightly less noisy step. After the last step, a picture appears. The original DDPM sampler used all 1000 steps. Faster samplers such as DDIM (Song and colleagues, 2020) and newer solvers get good images in 20 to 50 steps, and distilled models in only a few.</p>
{viz('revdenoise')}
{steps('One sampling step in words', [
    'Look at the current noisy image x<sub>t</sub> and the step number t.',
    'The network predicts the noise ε in it.',
    'Use the formula above to estimate the clean image x̂<sub>0</sub>.',
    'Mix x̂<sub>0</sub> with a little noise to land at the next, less noisy step.',
    'Repeat until t = 0.'])}
{note('Why does this beat a GAN? There is no game between two networks, just one stable regression loss, so training is calm and the model covers all kinds of images instead of collapsing on a few. The price is speed: many network passes per image instead of one.', 'tip')}
''', kw=['diffusion model', 'DDPM', 'forward process', 'noise schedule', 'beta', 'alpha bar', 'reverse process', 'denoising', 'U-Net', 'noise prediction', 'sampling', 'DDIM', 'cosine schedule'])

K.lesson('latent', 'Latent diffusion, Stable Diffusion and guidance', f'''
<p>Running diffusion on full size pixels is slow, because every one of many steps processes the whole image. <b>Latent diffusion</b> (Rombach and colleagues, CVPR 2022) had a clever idea: first squeeze the image with a VAE, run diffusion on the small latent, and decode only at the end. This model, released publicly as <b>Stable Diffusion</b> in 2022, put text to image generation on ordinary gaming GPUs.</p>
{table(['Part', 'Job in Stable Diffusion v1'], [
    ['VAE encoder and decoder', 'A 512 × 512 × 3 image becomes a 64 × 64 × 4 latent (8 times smaller each side), and back'],
    ['Text encoder', 'A CLIP text encoder turns the prompt into a list of vectors, one per token'],
    ['U-Net', 'Predicts the noise in the latent, and looks at the text vectors through cross attention'],
    ['Scheduler', 'Decides the steps and how much noise to remove at each one']])}
{fx('Latent size saving', frac('512 × 512 × 3', '64 × 64 × 4') + ' = ' + frac('786,432', '16,384') + ' = 48', 'Each diffusion step works on 48 times fewer numbers than the pixels.', key=True)}
<h3>Classifier free guidance</h3>
<p>A model that just follows the text loosely gives dull, off topic pictures. <b>Classifier free guidance</b> (Ho and Salimans) makes it follow the prompt harder. During training, the prompt is dropped for a small share of images, so the same network learns two things: the noise with the prompt and the noise with no prompt. When sampling, it predicts both, takes the difference (the direction the prompt adds) and stretches it by a scale <i>w</i>.</p>
{fx('Classifier free guidance', 'ε̂ = ε<sub>θ</sub>(<i>x</i><sub><i>t</i></sub>, ∅) + <i>w</i> · (ε<sub>θ</sub>(<i>x</i><sub><i>t</i></sub>, text) − ε<sub>θ</sub>(<i>x</i><sub><i>t</i></sub>, ∅))', '<i>w</i> = 1 is the plain prompt guess, <i>w</i> = 0 ignores the prompt. Stable Diffusion pipelines in diffusers use 7.5 by default. Very large <i>w</i> gives harsh, oversaturated images. A negative prompt replaces the empty prompt ∅ with words to steer away from.', key=True)}
{viz('cfgguide')}
{code('cfg')}
{setup('Stable Diffusion on your computer', [
    ('Hardware', 'An NVIDIA GPU with about 6 GB of memory or more runs Stable Diffusion v1.5 in half precision. Apple silicon Macs work with the "mps" device. On a CPU it works but takes minutes per image. Google Colab with a GPU is the easy option.'),
    ('Install', '<code>pip install diffusers transformers accelerate torch</code>. As of December 2026 diffusers is at version 0.43.0.'),
    ('First run', 'The pipeline downloads several gigabytes of weights from the Hugging Face Hub. Read the model licence on its page before using the images commercially.'),
    ('Seeds', 'Fix the generator seed to get the same image again. Change only the prompt or only the guidance scale to see what each one does.')])}
{local('Text to image with diffusers', L_SD, 'python', 'num_inference_steps sets how many denoising steps the scheduler uses. guidance_scale is w from the formula above.')}
{local('Write the denoising loop yourself', L_LOOP, 'python', 'This is the quickstart loop from the diffusers page. The model predicts the noise, scheduler.step removes it, and 50 steps turn random noise into a cat photo.')}
{deep('after the U-Net', '<p>Newer image models keep the latent idea but change the parts. Diffusion transformers (DiT, Peebles and Xie, 2023) replace the U-Net with a transformer over latent patches. Stable Diffusion 3 and several others train with flow matching, which learns a straight path from noise to image instead of a noise schedule, so fewer steps are needed. The ideas in this lesson, a latent space, text conditioning and guidance, carry over directly.</p>')}
''', kw=['latent diffusion', 'Stable Diffusion', 'VAE', 'latent space', 'CLIP text encoder', 'cross attention', 'U-Net', 'classifier free guidance', 'guidance scale', 'negative prompt', 'diffusers', 'DiT', 'flow matching'])

K.lesson('editing', 'Editing images with diffusion', f'''
<p>Generation from nothing is only part of the story. Most everyday uses edit a picture you already have: remove a tourist from a holiday photo, extend the sky, change a sketch into a painting, put your own dog into new scenes.</p>
{table(['Tool', 'How it works', 'Everyday use'], [
    ['Image to image', 'Add noise to your picture up to a chosen step, then denoise with a prompt. The strength sets how far you go back', 'Turn a rough sketch into a finished drawing'],
    ['Inpainting', 'Denoise only inside a mask and keep the rest of the image fixed', 'Remove a person or a wire from a photo'],
    ['Outpainting', 'Inpainting on new empty canvas around the edges', 'Make a portrait photo wide for a banner'],
    ['ControlNet (Zhang and colleagues, 2023)', 'A copy of the network reads an extra picture, such as edges, a depth map or a pose skeleton, and steers the layout', 'Keep the exact pose of a dancer while changing the style'],
    ['LoRA (Hu and colleagues, 2021)', 'Train two small low rank matrices beside frozen weights, a file of a few megabytes', 'Teach a style or a product look cheaply'],
    ['DreamBooth (Ruiz and colleagues, 2022)', 'Fine tune on a few photos of one subject with a rare word as its name', 'Your own pet or product in new scenes']])}
{fx('Image to image strength', 'denoising steps used = strength × num_inference_steps', 'The diffusers guide gives the example: 50 steps at strength 0.8 adds 40 steps of noise to the input and then denoises for 40 steps. Strength 1.0 more or less ignores the input.', key=True)}
{local('Image to image with diffusers', L_IMG2IMG, 'python', 'This follows the diffusers image to image guide. enable_model_cpu_offload moves parts of the model to the GPU only when they are needed, which saves GPU memory.')}
{lab('one photo, five strengths', '<p>Take one photo of your room. Run image to image with the prompt "a cosy room in watercolour" at strength 0.2, 0.4, 0.6, 0.8 and 1.0, all with the same seed. Put the five results side by side. Where does the layout of your room disappear? Then run the same at guidance 3 and 12 and compare.</p>')}
{note('Editing a photo of a real person to show them doing something they did not do is a deepfake, even if the tool was made for harmless edits. Ask permission, and label edited images.', 'warn')}
''', kw=['image editing', 'image to image', 'img2img', 'strength', 'inpainting', 'outpainting', 'mask', 'ControlNet', 'LoRA', 'low rank adaptation', 'DreamBooth', 'fine tuning'])

K.lesson('deepfakes', 'Deepfakes, watermarks and proving where a picture came from', f'''
<p>The same tools that remove a tourist from a photo can put words into a real person\'s mouth. A <b>deepfake</b> is fake image, video or audio of a real person or event that looks genuine. Engineers who build or deploy generative models need to know how fakes are used, and what can and cannot be done about them.</p>
{scene('the video call where everyone was fake', '<p>In January 2024 a finance employee in the Hong Kong office of Arup, the British engineering firm, received a message about a confidential transaction from someone claiming to be the company\'s UK based chief financial officer. The employee was doubtful, so a video call was set up. On the call were the CFO and several colleagues, with familiar faces and voices. All of them were deepfakes. Convinced, the employee made a series of transfers to five Hong Kong bank accounts, about 200 million Hong Kong dollars, roughly 25 million US dollars. The fraud was found only when the employee later checked with head office. Hong Kong police described the case in February 2024, and Arup confirmed in May 2024 that it was the victim. The lesson: a face on a screen is no longer proof of who is there. Companies now confirm payment requests through a second channel they already trust, such as calling back on a known number.</p>')}
<h3>Detecting fakes is a race</h3>
<p>Detectors look for traces that generators leave: odd textures, frequency patterns, mistakes in reflections or hands. They work on fakes from the generators they were trained on, and often fail on a new generator, or after the image is resized and compressed by a social network. Detection alone cannot keep up. So the industry is adding two other tools.</p>
{table(['Tool', 'What it does', 'Weak spot'], [
    ['Invisible watermark (for example Google DeepMind\'s SynthID)', 'The generator hides a signal in the pixels that people cannot see but a detector can find, designed to survive common edits such as cropping and compression', 'Only marks content from tools that add it. Strong edits can weaken it'],
    ['Content Credentials (C2PA standard)', 'A cryptographically signed record (a manifest) attached to the file says which camera or app made it and what edits were made. Any change to the pixels breaks the signature check', 'Can be stripped, for example by a screenshot. A missing credential proves nothing'],
    ['Detectors', 'A classifier says real or generated', 'Falls behind new generators, gives false alarms on real photos']])}
<p>Google DeepMind announced SynthID for images on 29 August 2023. In May 2025 Google said more than 10 billion pieces of content had been watermarked with it and opened a SynthID Detector portal for checking. C2PA is an open standard from the Coalition for Content Provenance and Authenticity. Its specification describes a manifest made of <b>assertions</b> (facts such as "edited with this tool"), a signed <b>claim</b>, and a <b>hard binding</b>, a hash of the content that shows the file was not changed after signing. The two ideas work together: the specification even allows a watermark as a <b>soft binding</b> that can point back to a stripped manifest.</p>
<h3>The law</h3>
<p>The EU AI Act\'s Article 50, listed to apply from 2 August 2026, requires providers of systems that generate images, video, audio or text to mark the outputs in a machine readable way so they can be detected as artificially generated, and requires people who publish deepfakes to disclose that the content is generated or manipulated, with lighter rules for clearly artistic or satirical work. Several other countries have their own rules on labelling and on deepfakes of real people.</p>
{table(['If you ship a generator', 'Do this'], [
    ['Every output', 'Add an invisible watermark and Content Credentials, and say so in your terms'],
    ['Photo real people', 'Block or restrict real public figures, and never allow sexual or abusive images of real people'],
    ['Editing tools', 'Keep the original, record edits in the credentials, and show a visible label in your app'],
    ['Payments and identity', 'Never trust a face or voice on a call alone. Confirm through a second known channel']])}
{ladder(
    '<p>Generative models make new pictures. An autoencoder squeezes and rebuilds, a GAN plays forger against detective, and a diffusion model learns to clean noise away a little at a time until a picture appears. Fakes of real people are a real danger, so good tools label what they make.</p>',
    '<p>VAEs sample z = μ + σε and add a KL term. GANs play min over G, max over D, and can collapse onto one mode. DDPM noises with x<sub>t</sub> = √ᾱ<sub>t</sub> x<sub>0</sub> + √(1 − ᾱ<sub>t</sub>) ε and trains ε<sub>θ</sub> with a squared loss. Stable Diffusion runs this on a 64 × 64 × 4 VAE latent with CLIP text and classifier free guidance.</p>',
    '<p>The DDPM loss is a reweighted variational bound, and ε prediction is equivalent to learning the score ∇ log p(x<sub>t</sub>). The cosine schedule avoids wasting steps on near pure noise. Guidance ε<sub>∅</sub> + w(ε<sub>c</sub> − ε<sub>∅</sub>) trades diversity for prompt fidelity, measured by FID against CLIP score. Provenance combines hard bound signed C2PA manifests with soft binding watermarks such as SynthID.</p>',
    '<p>Research directions include flow matching and consistency models for one or few step generation, diffusion transformers at scale, video and 3D generation, controllable editing, memorisation and copyright of training images, watermark robustness against removal attacks, and detecting fakes from unseen generators.</p>')}
''', kw=['deepfake', 'Arup', 'fraud', 'detection', 'watermark', 'SynthID', 'C2PA', 'Content Credentials', 'manifest', 'provenance', 'hard binding', 'soft binding', 'EU AI Act', 'Article 50', 'labelling'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'What does a generative model do?', ['Labels images', 'Makes new images that look like the training images', 'Counts objects', 'Compresses files only'], 1,
       'It creates.', 'A generative model learns what the training images look like so it can make new ones.')
K.quiz('e', 'In a GAN, what does the discriminator do?', ['Makes images', 'Says whether an image is real or fake', 'Adds noise', 'Reads the prompt'], 1,
       'The detective.', 'The discriminator judges real against fake, and the generator tries to fool it.')
K.quiz('e', 'In the forward diffusion process, what happens to the image?', ['It gets sharper', 'Noise is added a little at a time until only noise is left', 'It is cropped', 'It is labelled'], 1,
       'Ink spreading in water.', 'Forward diffusion is fixed arithmetic that mixes in more and more random noise.')
K.quiz('e', 'What is a deepfake?', ['Any blurry photo', 'Generated or manipulated image, video or audio of a real person or event that looks genuine', 'A hidden watermark', 'A kind of GAN loss'], 1,
       'Fake but convincing.', 'A deepfake imitates real people or events so it falsely appears authentic.')
K.quiz('m', 'What is mode collapse in a GAN?', ['The discriminator crashes', 'The generator makes only one or a few kinds of image, losing variety', 'The images become noise', 'Training is too slow'], 1,
       'Only perfect 1s, never 7s.', 'The generator finds a few outputs that fool the judge and stops covering the rest of the data.')
K.quiz('m', 'What does the diffusion network learn to predict during training?', ['The class label', 'The noise that was added to the image', 'The prompt', 'The next pixel'], 1,
       'ε.', 'Given x_t and t, the network predicts ε, and the loss is the squared error to the true noise.')
K.quiz('m', 'Why does Stable Diffusion run diffusion in a latent space?', ['To get better colours', 'Each step works on a 64 × 64 × 4 latent, 48 times fewer numbers than a 512 × 512 image, so it is much faster', 'Because text needs it', 'It does not'], 1,
       'Squeeze first.', 'Latent diffusion uses a VAE to compress the image, which makes every step far cheaper.')
K.quiz('m', 'With classifier free guidance, what happens at w = 0?', ['The prompt is followed strongly', 'The prompt is ignored, only the empty prompt guess is used', 'The image is black', 'Nothing is generated'], 1,
       'Put w = 0 in the formula.', 'ε̂ = ε(∅) + 0 × (...) = ε(∅), so the text has no effect.')
K.quiz('h', 'What does the VAE reparameterisation trick do?', ['Removes the decoder', 'Writes z = μ + σε so the randomness is in ε and gradients can reach μ and σ', 'Adds a discriminator', 'Uses a fixed code'], 1,
       'Move the dice outside.', 'Sampling directly from N(μ, σ²) blocks gradients. Writing it as μ + σε keeps the path differentiable.')
K.quiz('h', 'An image to image run uses 50 steps and strength 0.6. How many denoising steps run?', ['6', '30', '50', '60'], 1,
       'strength × steps.', '0.6 × 50 = 30 steps of noise are added and then removed.')
K.quiz('x', 'What does a C2PA hard binding do?', ['Hides a watermark', 'Stores a cryptographic hash of the content so the signed manifest proves the file was not changed after signing', 'Blocks screenshots', 'Detects deepfakes automatically'], 1,
       'A hash in a signed claim.', 'The hard binding ties the manifest to exactly these bytes. A watermark can serve as a soft binding instead.')
K.quiz('x', 'Why is a missing Content Credential not proof that an image is fake?', ['It always is proof', 'Credentials can be stripped, for example by a screenshot or a re upload, and many real cameras do not add them', 'Credentials are only for video', 'Because C2PA is secret'], 1,
       'Absence is not evidence.', 'Credentials prove what they cover when present. Their absence only means nothing can be said from them.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'A VAE encoder gives μ = 2 and σ = 0.5. The random draw is ε = 1. What is z?', '2.5', 'z = μ + σε.',
       ['σ × ε = 0.5 × 1 = 0.5.', 'Add μ.', eq('z = 2 + 0.5 = 2.5')], check=2.5, tol=1e-9)
K.calc('e', 'Stable Diffusion v1 makes a 512 × 512 image from a latent 8 times smaller on each side. What is the latent width?', '64', '512 ÷ 8.',
       ['The VAE shrinks each side by 8.', '512 ÷ 8.', eq('64, so the latent is 64 × 64 × 4')], check=64)
K.calc('e', 'Image to image with 50 steps and strength 0.8. How many denoising steps run?', '40', 'strength × steps.',
       ['Multiply the steps by the strength.', '0.8 × 50.', eq('40 steps')], check=40)
K.calc('m', 'Every step has β = 0.02. What is ᾱ after 3 steps? Give four decimals.', '0.9412', 'ᾱ = (1 − β)³.',
       ['1 − 0.02 = 0.98.', '0.98³ = 0.98 × 0.98 × 0.98.', eq('ᾱ ≈ 0.9412')], check=0.98 ** 3, tol=0.00006)
K.calc('m', 'At ᾱ = 0.64, what fraction of the picture is kept, √ᾱ, and what is the noise weight √(1 − ᾱ)? Give the noise weight.', '0.6', '√0.36.',
       ['Signal weight √0.64 = 0.8.', '1 − 0.64 = 0.36.', eq('noise weight √0.36 = 0.6')], check=0.6, tol=1e-9)
K.calc('m', 'A pixel x₀ = 0.5 is noised with ᾱ = 0.64 and ε = 1. What is x_t?', '1', '0.8 × 0.5 + 0.6 × 1.',
       ['√ᾱ = 0.8 and √(1 − ᾱ) = 0.6.', '0.8 × 0.5 = 0.4 and 0.6 × 1 = 0.6.', eq('x_t = 0.4 + 0.6 = 1.0')], check=1, tol=1e-9)
K.calc('m', 'Same step: x_t = 1.0, ᾱ = 0.64, and the network guesses ε = 1 exactly. What clean pixel does it recover?', '0.5', '(x_t − 0.6ε) ÷ 0.8.',
       ['1.0 − 0.6 × 1 = 0.4.', 'Divide by √ᾱ = 0.8.', eq('x̂₀ = 0.4 ÷ 0.8 = 0.5')], check=0.5, tol=1e-9)
K.calc('h', 'Guidance with w = 7.5. The empty prompt guess is 0.2 and the text guess is 0.3 for one number. What is the guided value?', '0.95', '0.2 + 7.5 × (0.3 − 0.2).',
       ['Difference: 0.3 − 0.2 = 0.1.', '7.5 × 0.1 = 0.75.', eq('0.2 + 0.75 = 0.95')], check=0.95, tol=1e-9)
K.calc('h', 'How many times fewer numbers does a 64 × 64 × 4 latent have than a 512 × 512 × 3 image?', '48', 'Divide the two counts.',
       ['Image: 512 × 512 × 3 = 786,432.', 'Latent: 64 × 64 × 4 = 16,384.', eq('786,432 ÷ 16,384 = 48')], check=48)
K.calc('h', 'One dimensional VAE with μ = 1 and σ = 1. What is KL = ½(μ² + σ² − 1 − ln σ²)?', '0.5', 'ln 1 = 0.',
       ['μ² = 1 and σ² = 1.', 'ln σ² = ln 1 = 0.', eq('½(1 + 1 − 1 − 0) = 0.5')], check=0.5, tol=1e-9)
K.calc('x', 'A GAN discriminator outputs D = 0.5 for a real image. What is its loss −log D for that image, to three decimals?', '0.693', 'ln 2.',
       ['−log 0.5 = log 2.', 'Natural log of 2.', eq('≈ 0.693'), 'At the ideal end point D = 0.5 everywhere, so this is the loss when the judge can only guess.'], check=0.6931471806, tol=0.0006)
K.calc('x', 'A sampler takes 0.06 seconds per network pass. With guidance, each step needs two passes (with and without the prompt). How long do 30 steps take, in seconds?', '3.6', '30 × 2 × 0.06.',
       ['Passes: 30 steps × 2 = 60.', '60 × 0.06 seconds.', eq('3.6 seconds'), 'In practice both passes run together as one batch of two, so the wall time is less than double.'], check=3.6, tol=1e-9)

# ---------------------------------------------------------------- assignments
K.assign('alpha_bar', 'e', 'Signal left after t steps',
         '<p>Write <code>alpha_bar(betas, t)</code> that returns the product of (1 − β) for the first <code>t</code> values of the list <code>betas</code>, rounded to 4 decimals. For t = 0 return 1.0.</p>',
         '''
def alpha_bar(betas, t):
    # your code here
    pass
''', [('alpha_bar([0.02, 0.02, 0.02], 3)', 0.9412), ('alpha_bar([0.1, 0.5], 2)', 0.45), ('alpha_bar([0.3], 0)', 1.0)],
         '''
def alpha_bar(betas, t):
    a = 1.0
    for b in betas[:t]:
        a *= 1 - b
    return round(a, 4)
''', 'Start from 1 and multiply by (1 − β) for each step.',
         '<p>Because ᾱ is a product of numbers just below 1, it shrinks slowly at first and then quickly. That is why the schedule matters so much.</p>')
K.assign('add_noise', 'm', 'Jump straight to step t',
         '<p>Write <code>add_noise(x0, eps, abar)</code>. <code>x0</code> and <code>eps</code> are lists of the same length. Return the list √abar · x0 + √(1 − abar) · eps, each value rounded to 3 decimals.</p>',
         '''
from math import sqrt

def add_noise(x0, eps, abar):
    # your code here
    pass
''', [('add_noise([0.5, -1.0], [1.0, 0.0], 0.64)', [1.0, -0.8]), ('add_noise([0.3], [2.0], 1.0)', [0.3]), ('add_noise([0.9], [-0.5], 0.0)', [-0.5])],
         '''
from math import sqrt

def add_noise(x0, eps, abar):
    a, b = sqrt(abar), sqrt(1 - abar)
    return [round(a * x + b * e, 3) for x, e in zip(x0, eps)]
''', 'Work out the two weights once, then loop over the pairs.',
         '<p>abar = 1 means no noise yet, and abar = 0 means pure noise. Real training picks t at random for every image so the network sees all noise levels.</p>')
K.assign('predict_x0', 'm', 'From a noise guess back to the image',
         '<p>Write <code>predict_x0(xt, eps_hat, abar)</code> that returns (xt − √(1 − abar) · eps_hat) ÷ √abar for one number, rounded to 3 decimals.</p>',
         '''
from math import sqrt

def predict_x0(xt, eps_hat, abar):
    # your code here
    pass
''', [('predict_x0(1.0, 1.0, 0.64)', 0.5), ('predict_x0(0.8, 0.0, 0.64)', 1.0), ('predict_x0(0.3, 0.2, 0.25)', 0.254)],
         '''
from math import sqrt

def predict_x0(xt, eps_hat, abar):
    return round((xt - sqrt(1 - abar) * eps_hat) / sqrt(abar), 3)
''', 'Undo the forward formula: subtract the noise part, then divide by the signal weight.',
         '<p>When abar is small, dividing by √abar makes any error in the noise guess much bigger. That is why early sampling steps give only a rough picture.</p>')
K.assign('guidance', 'h', 'Classifier free guidance',
         '<p>Write <code>guide(e_empty, e_text, w)</code> that returns the list e_empty + w · (e_text − e_empty), each value rounded to 3 decimals.</p>',
         '''
def guide(e_empty, e_text, w):
    # your code here
    pass
''', [('guide([0.2, -0.1], [0.3, 0.1], 7.5)', [0.95, 1.4]), ('guide([0.2], [0.3], 0)', [0.2]), ('guide([0.2], [0.3], 1)', [0.3])],
         '''
def guide(e_empty, e_text, w):
    return [round(u + w * (c - u), 3) for u, c in zip(e_empty, e_text)]
''', 'Take the difference for each number, multiply by w, add the empty guess.',
         '<p>The tests check the two easy cases: w = 0 ignores the prompt and w = 1 gives the plain prompt guess. Values above 1 push past it.</p>')

K.must('VAE', 'Encoder gives μ and σ, sample z = μ + σε, decode, and add KL to N(0, 1). Good latent spaces, somewhat blurry samples. Used as the compressor in Stable Diffusion.')
K.must('GAN', 'Generator against discriminator: min over G, max over D of E[log D(x)] + E[log(1 − D(G(z)))]. Fast, sharp, but unstable and prone to mode collapse. Judge with FID.')
K.must('Diffusion', 'x_t = √ᾱ_t x_0 + √(1 − ᾱ_t) ε, ᾱ_t = Π(1 − β). DDPM: β from 0.0001 to 0.02 over T = 1000. Train ε_θ with a squared loss, sample by removing noise step by step.')
K.must('Stable Diffusion and guidance', 'Diffusion on a 64 × 64 × 4 VAE latent with CLIP text and cross attention. Guidance ε = ε(∅) + w(ε(text) − ε(∅)), default 7.5. Img2img runs strength × steps.')
K.must('Deepfakes and provenance', 'Detectors fall behind new generators. Use invisible watermarks (SynthID) plus signed C2PA Content Credentials. EU AI Act Article 50 asks for machine readable marking and deepfake disclosure.')

T = K.topic(
    slug='generative-models', topic='generative', step=(8, 'Vision meets language and 3D', 'cv-vlm', 'How modern models connect pictures with words, segment anything on request, generate and restore images, and recover depth from several views.', 'Masters and research'),
    title='Generative models: VAEs, GANs and diffusion', short='Generative models', badge='8.2', minutes=60, added='2026-12-24',
    lead='See how an autoencoder squeezes and rebuilds, how a GAN plays forger against detective and why it collapses, how diffusion adds noise and learns to take it away, how Stable Diffusion works in a small latent space with guidance, how to edit photos, and how watermarks and Content Credentials fight deepfakes.',
    desc='Autoencoders, VAEs and the reparameterisation trick, GANs, mode collapse and FID, DDPM forward and reverse diffusion, noise schedules, noise prediction, latent diffusion and Stable Diffusion, classifier free guidance, image to image, inpainting, ControlNet, LoRA, DreamBooth, deepfakes, SynthID, C2PA and the EU AI Act Article 50.',
    summary='VAEs, GANs and mode collapse, diffusion forward and reverse, noise schedules, Stable Diffusion, guidance, image editing and deepfake provenance.',
    keywords=['generative model', 'autoencoder', 'VAE', 'GAN', 'mode collapse', 'diffusion', 'DDPM', 'noise schedule', 'latent diffusion', 'Stable Diffusion', 'classifier free guidance', 'inpainting', 'ControlNet', 'deepfake', 'C2PA'],
    recap='<p>VAEs learn a smooth latent space, GANs learn by fooling a discriminator but can collapse, and diffusion models learn to predict and remove noise in many small steps. Stable Diffusion runs diffusion in a compressed latent with text conditioning and classifier free guidance, and the same machinery edits photos. Because fakes of real people cause real harm, generators should watermark and sign what they make.</p>')
