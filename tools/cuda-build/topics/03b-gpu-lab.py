# Chapter 2.1: Set up your GPU lab. Added in the December 2026 gap round, because no chapter showed a learner how to
# get a GPU, install the tools or read what they print. Facts checked on 24 December 2026 against:
#   CUDA Toolkit release notes (13.4 Update 2 page, driver table and minor version compatibility: 13.x needs driver
#   580 or newer, 12.x needs 525 or newer), CUDA 13.0 release notes (offline compilation for Maxwell, Pascal and Volta
#   removed, Windows display driver no longer bundled), NVIDIA blog "CUDA Toolkit 12.8 delivers NVIDIA Blackwell
#   support", CUDA GPUs compute capability list (T4 7.5, A100 8.0, H100 9.0, B200 10.0, RTX 5090 12.0),
#   CUDA on WSL user guide, NVIDIA Container Toolkit install guide, developer.nvidia.com/ERR_NVGPUCTRPERM,
#   Numba 0.64 docs (built-in CUDA target deprecated, pip install numba-cuda) and the numba-cuda install page.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, code, viz, eq, setup, lab, local
from cudakit import cu, sh, nb, flow

K = Kit()

QUERY = r'''
#include <cstdio>
#include <cuda_runtime.h>

// A small deviceQuery: print what the runtime knows about every GPU it can see
int main() {
    int count = 0;
    cudaError_t e = cudaGetDeviceCount(&count);
    if (e != cudaSuccess) {
        printf("No usable GPU: %s\n", cudaGetErrorString(e));
        return 1;
    }
    int drv = 0, rt = 0;
    cudaDriverGetVersion(&drv);
    cudaRuntimeGetVersion(&rt);
    printf("Driver supports CUDA %d.%d, program built with runtime %d.%d\n",
           drv / 1000, (drv % 1000) / 10, rt / 1000, (rt % 1000) / 10);
    for (int d = 0; d < count; ++d) {
        cudaDeviceProp p;
        cudaGetDeviceProperties(&p, d);
        printf("GPU %d: %s\n", d, p.name);
        printf("  compute capability %d.%d  (compile with -arch=sm_%d%d)\n", p.major, p.minor, p.major, p.minor);
        printf("  SMs %d, warp size %d, max threads per block %d\n", p.multiProcessorCount, p.warpSize, p.maxThreadsPerBlock);
        printf("  global memory %.1f GiB, L2 %d KiB, shared per block %zu KiB\n",
               p.totalGlobalMem / 1073741824.0, p.l2CacheSize / 1024, p.sharedMemPerBlock / 1024);
    }
    return 0;
}
'''

HELLO = r'''
#include <cstdio>

__global__ void hello() {
    printf("block %d thread %d says hi\n", blockIdx.x, threadIdx.x);
}

int main() {
    hello<<<2, 4>>>();
    cudaError_t e = cudaDeviceSynchronize();
    printf("status: %s\n", cudaGetErrorString(e));
    return 0;
}
'''

K.code('compat', r'''
# Will this toolkit run on my driver? The rule from NVIDIA's release notes (checked December 2026):
# minor version compatibility lets any 13.x toolkit run on driver 580 or newer, and any 12.x toolkit on 525 or newer.
# (Some features of a newer minor release can still need the newer driver of that release.)
MIN = {12: 525, 13: 580}
driver = float(input("Driver version from nvidia-smi (for example 550.54) ") or 550.54)
toolkit = input("Toolkit version you want (for example 13.0) ") or "13.0"
major = int(toolkit.split(".")[0])
need = MIN.get(major)
print("driver", driver, "toolkit", toolkit)
if need is None:
    print("this page only knows the 12.x and 13.x rules")
elif driver >= need:
    print("OK: a", major, "x toolkit needs driver", need, "or newer")
else:
    print("TOO OLD: a", major, "x toolkit needs driver", need, "or newer, so update the driver first")
''', stdin='550.54\n13.0\n')

K.code('arch', r'''
# Which -arch flag do I pass to nvcc, and which toolkits can still build for this GPU?
# Compute capabilities from NVIDIA's CUDA GPUs page. CUDA 13.0 removed offline compilation for
# Maxwell (5.x), Pascal (6.x) and Volta (7.0), so those GPUs need a 12.x toolkit.
GPUS = {"T4": 7.5, "V100": 7.0, "A100": 8.0, "RTX 3090": 8.6, "RTX 4090": 8.9, "L4": 8.9,
        "H100": 9.0, "B200": 10.0, "RTX 5090": 12.0}
name = input("GPU name ") or "T4"
cc = GPUS.get(name)
if cc is None:
    print("not in this small table, run deviceQuery to read it")
else:
    flag = "sm_" + str(cc).replace(".", "")
    print(name, "has compute capability", cc, "so use -arch=" + flag)
    if cc < 7.5:
        print("CUDA 13 cannot build for it, install a CUDA 12.x toolkit")
    else:
        print("both CUDA 12.x and 13.x can build for it")
''', stdin='T4\n')

K.code('fit', r'''
# Will my arrays fit in the GPU memory? A Colab T4 has 16 GB on the box, about 15 GiB usable.
n = int(input("Elements per array ") or 200_000_000)
arrays = int(input("How many float32 arrays ") or 3)
gpu_gib = float(input("GPU memory in GiB ") or 15.0)
need = n * 4 * arrays / 2**30
print(f"need {need:.2f} GiB of {gpu_gib} GiB")
print("fits" if need < 0.9 * gpu_gib else "too big: process it in chunks or use a bigger GPU")
''', stdin='200000000\n3\n15\n')

K.lesson('ways', 'Three ways to get a GPU, and one way without', f'''
<p>Before you can write a single kernel, you need a computer with an NVIDIA GPU, a <b>driver</b> that talks to it, and a <b>toolkit</b> that turns your code into GPU instructions. This chapter sets up that lab, step by step, so the rest of the course is something you run and not only read.</p>
<p>You have four choices. Most learners start with the first one and never feel stuck.</p>
{table(['Where', 'What you need', 'Cost', 'Good for'], [
    ['Google Colab', 'a Google account and a browser', 'free tier, with limits on hours', 'every chapter of this course, a T4 GPU'],
    ['Your own PC', 'an NVIDIA graphics card, Linux, Windows or WSL2', 'the card you already own', 'long runs, profilers, games and study'],
    ['A cloud machine', 'an account with a cloud provider', 'paid by the hour', 'big GPUs such as A100, H100 or B200'],
    ['No GPU at all', 'Python, or a browser', 'free', 'learning the ideas, reading PTX']])}
<p>A <b>GPU</b> is the card. The <b>driver</b> is the program from NVIDIA that lets the operating system use the card. The <b>CUDA toolkit</b> holds <code>nvcc</code> (the compiler), the runtime library, the math libraries and the profilers. You need a new enough driver for the toolkit you pick, and that rule is the most common reason a first install fails.</p>
{flow(('GPU', 'the hardware, with a compute capability such as 7.5'), ('Driver', 'nvidia-smi shows its version'), ('Toolkit', 'nvcc --version shows it'), ('Your program', 'built for the right sm_XY'))}
{scene('a learner\'s first evening', '<p>Priya has a laptop with no NVIDIA card and an exam in a month. She opens Colab, switches the runtime to a T4 GPU, types <code>!nvidia-smi</code>, and sees a real data centre GPU listed under her name in less than a minute. That evening she compiles her first kernel without installing anything. Later she adds a cheap second hand card to her desktop to run the profiler for longer. Most people learn CUDA this way: borrow first, buy later.</p>')}
{viz('buildpath')}
<p>The picture above shows what happens to your <code>.cu</code> file. nvcc splits it into host code (normal C++ for the CPU) and device code. Device code becomes <b>PTX</b>, a virtual GPU assembly, and then <b>SASS</b>, the real machine code for one GPU family. Both can be packed in the program. If only PTX is packed, the driver compiles it on the first run (just in time). If the SASS is for a different family and there is no PTX, the kernel cannot run and you get an error.</p>
''', kw=['Colab', 'driver', 'toolkit', 'nvcc', 'PTX', 'SASS', 'compute capability'])

K.lesson('colab', 'Google Colab with a T4, step by step', f'''
<p>Colab is a free Jupyter notebook in your browser. Its free tier gives you a <b>Tesla T4</b>, a data centre GPU with compute capability 7.5 and 16 GB of memory. Usage limits change, so expect the session to stop after some hours or when you are idle.</p>
{setup('a GPU notebook in Colab', [
    ('Open', 'colab.research.google.com and sign in. Choose New notebook.'),
    ('Runtime', 'Runtime menu, Change runtime type, Hardware accelerator: T4 GPU, Save.'),
    ('Check', 'In a code cell type <code>!nvidia-smi</code> and press Shift and Enter. You should see Tesla T4.'),
    ('Compiler', 'Type <code>!nvcc --version</code>. Colab images ship with a CUDA toolkit, and the last line names its release.'),
    ('Write', 'Start a cell with <code>%%writefile hello.cu</code> and paste a CUDA program under it. Running the cell saves the file.'),
    ('Build and run', '<code>!nvcc -arch=sm_75 hello.cu -o hello</code> then <code>!./hello</code>.'),
    ('Python', 'For the Python notebooks of this course, <code>!pip install numba-cuda</code> once per session if the import fails.')])}
{sh('In a Colab cell (the ! sends the line to the shell)', """!nvidia-smi
!nvcc --version
!nvcc -arch=sm_75 hello.cu -o hello
!./hello""", out="""block 0 thread 0 says hi
block 0 thread 1 says hi
block 0 thread 2 says hi
block 0 thread 3 says hi
block 1 thread 0 says hi
block 1 thread 1 says hi
block 1 thread 2 says hi
block 1 thread 3 says hi
status: no error""", cap='What ./hello prints (block order can change from run to run)')}
{cu('hello.cu', HELLO, {3: '__global__ marks a kernel: it runs on the GPU and is called from the CPU.', 4: 'printf works inside kernels. The text is sent back when the GPU finishes.', 8: '2 blocks of 4 threads: 8 lines of output.', 9: 'The launch returns at once. The sync waits for the GPU and returns the first error.'})}
<p><b>Why -arch=sm_75?</b> sm_75 is the T4. If you leave the flag out, a recent nvcc picks its own default target, which can be newer than the T4, and the program fails with "no kernel image is available for execution on the device". Naming the GPU you have removes that surprise. On your own machine <code>-arch=native</code> asks nvcc to build for the GPUs it finds.</p>
{viz('smiread')}
{note('Colab disks are wiped when the session ends. Save .cu files to Google Drive (Files panel, Mount Drive) or download them before you leave.', 'warn')}
''', kw=['Colab', 'T4', 'runtime type', 'nvidia-smi', '%%writefile', '!nvcc', 'sm_75', 'no kernel image'])

K.lesson('smi', 'Reading nvidia-smi and nvcc --version', f'''
<p>Two commands answer most "why does it not work" questions. Read them before you read anything else.</p>
{sh('Two commands to read first', """nvidia-smi
nvcc --version""", out="""+-----------------------------------------------------------------------------+
| NVIDIA-SMI 550.54.15    Driver Version: 550.54.15    CUDA Version: 12.4     |
|-------------------------------+----------------------+----------------------+
| GPU  Name        Persistence-M| Bus-Id        Disp.A | Volatile Uncorr. ECC |
| Fan  Temp  Perf  Pwr:Usage/Cap|         Memory-Usage | GPU-Util  Compute M. |
|   0  Tesla T4            Off  | 00000000:00:04.0 Off |                    0 |
| N/A   44C    P8     9W /  70W |      0MiB / 15360MiB |      0%      Default |
+-------------------------------+----------------------+----------------------+
nvcc: NVIDIA (R) Cuda compiler driver
Cuda compilation tools, release 12.4, V12.4.131""", cap='An example. Your versions and numbers will differ')}
{table(['Field', 'What it tells you'], [
    ['Driver Version', 'the NVIDIA driver installed on the machine'],
    ['CUDA Version (top right of nvidia-smi)', 'the newest CUDA this driver can run. It is not the toolkit you installed'],
    ['release in nvcc --version', 'the toolkit that compiles your code. It must be at most what the driver supports, or covered by minor version compatibility'],
    ['Memory-Usage', 'memory in use and total. A T4 shows about 15 GiB usable'],
    ['GPU-Util', 'how busy the GPU was in the last sample. 0 percent while your program runs means it is waiting on the CPU or on copies'],
    ['Perf (P0 to P12)', 'power state. P0 is full speed, P8 is idle'],
    ['Pwr: Usage / Cap', 'watts now and the limit. A T4 is a 70 W card']])}
{steps('Is my setup consistent? A worked reading', [
    'nvidia-smi says Driver 550.54.15 and CUDA Version 12.4.',
    'nvcc --version says release 12.4. The toolkit is not newer than what the driver supports, so it works.',
    'If nvcc said release 13.0, the driver 550 is below 580, the minimum for any 13.x toolkit. Programs would fail with a driver too old error.',
    eq('Fix: update the driver, or install a 12.x toolkit')])}
{code('compat')}
{note('nvidia-smi -l 1 refreshes every second. Run it in a second terminal while your program runs to see memory and use climb.', 'tip')}
''', kw=['nvidia-smi', 'nvcc --version', 'driver version', 'CUDA Version', 'GPU-Util', 'P-state'])

K.lesson('local', 'Install CUDA on your own computer', f'''
<p>A local install takes longer than Colab but gives you the profilers, long runs and no time limit. The order is always the same: <b>driver first, then toolkit, then a test</b>.</p>
{viz('drvcheck')}
<p><b>Which toolkit?</b> NVIDIA ships two families side by side. As checked in December 2026, the newest release listed in NVIDIA's release notes was CUDA 13.4 (Update 2), and 12.9 was the last of the 12 family. CUDA 12.8 was the first release with Blackwell support (sm_100, sm_120). CUDA 13.0 removed offline compilation for Maxwell, Pascal and Volta, so a GTX 1080 (Pascal) or a V100 (Volta) needs a 12.x toolkit. CUDA 13 supports Turing (the T4, RTX 20 series) and every newer GPU.</p>
{table(['Toolkit family', 'Minimum driver (minor version compatibility)', 'Oldest GPU it builds for'], [
    ['CUDA 12.x', '525 or newer', 'Maxwell (compute capability 5.0)'],
    ['CUDA 13.x', '580 or newer', 'Turing (compute capability 7.5)']])}
{setup('Linux (Ubuntu)', [
    ('Driver', 'Install the NVIDIA driver from your distribution (Ubuntu: Software and Updates, Additional Drivers) or from nvidia.com. Reboot, then run <code>nvidia-smi</code>.'),
    ('Toolkit', 'Go to developer.nvidia.com/cuda-downloads, pick Linux, your distribution and "deb (network)". Run the commands it shows. Install the <code>cuda-toolkit</code> package so the driver you already chose is not replaced.'),
    ('PATH', 'Add <code>export PATH=/usr/local/cuda/bin:$PATH</code> to <code>~/.bashrc</code>, open a new terminal, run <code>nvcc --version</code>.'),
    ('Test', 'Build the small deviceQuery below, or clone github.com/NVIDIA/cuda-samples and build its deviceQuery.')])}
{setup('Windows 10 or 11 with WSL2 (Linux inside Windows)', [
    ('Windows driver', 'Install the normal NVIDIA Windows driver. It also serves WSL2. NVIDIA says: do not install any Linux display driver inside WSL.'),
    ('WSL', 'In PowerShell: <code>wsl --install</code>, then open Ubuntu.'),
    ('Toolkit', 'On the downloads page pick Linux, x86_64, WSL-Ubuntu. Install only the <code>cuda-toolkit-X-Y</code> package. The <code>cuda</code> and <code>cuda-drivers</code> packages try to install a Linux driver and break WSL.'),
    ('Test', '<code>nvidia-smi</code> and <code>nvcc --version</code> inside Ubuntu.')])}
{setup('Windows, native', [
    ('Compiler', 'Install Visual Studio (the free Community edition) with "Desktop development with C++". nvcc uses its C++ compiler for host code.'),
    ('Driver', 'Install the NVIDIA driver. Since CUDA 13.0 the toolkit installer no longer bundles the Windows display driver.'),
    ('Toolkit', 'Run the Windows installer from developer.nvidia.com/cuda-downloads.'),
    ('Test', 'Open "x64 Native Tools Command Prompt", run <code>nvcc --version</code> and build deviceQuery.')])}
<p>On a Colab T4 it prints lines like these. The exact memory figure moves a little with the driver.</p>
{cu('device_query.cu', QUERY, {7: 'Returns an error if there is no driver or no GPU. Check it before anything else.', 13: 'Both versions are coded as 1000 × major + 10 × minor, so 12040 means 12.4.', 19: 'cudaDeviceProp has dozens of fields. These are the ones this course uses most.', 21: 'major and minor are the compute capability. They give the sm_XY you pass to nvcc.'},
    out="""Driver supports CUDA 12.4, program built with runtime 12.4
GPU 0: Tesla T4
  compute capability 7.5  (compile with -arch=sm_75)
  SMs 40, warp size 32, max threads per block 1024
  global memory 14.6 GiB, L2 4096 KiB, shared per block 48 KiB""")}
{code('arch')}
''', kw=['install', 'Linux', 'WSL2', 'Windows', 'Visual Studio', 'deviceQuery', 'CUDA 12', 'CUDA 13', 'driver 580'])

K.lesson('tools', 'Profilers, containers and the permission error', f'''
<p>The toolkit already contains the command line profilers: <code>nsys</code> (Nsight Systems, the timeline) and <code>ncu</code> (Nsight Compute, one kernel in depth). The desktop programs that open their report files are separate free downloads from developer.nvidia.com for Windows, macOS and Linux, so you can profile on a remote Linux box and read the report on your laptop. Chapter 11.1 shows how to read them.</p>
{sh('Profile on the GPU machine, read the report anywhere', """nsys profile -o timeline ./vadd
ncu --set full -o kernel ./vadd
# copy timeline.nsys-rep and kernel.ncu-rep to your laptop and open them in the Nsight GUIs""")}
<p><b>The error everybody hits.</b> On many Linux machines <code>ncu</code> stops with <code>ERR_NVGPUCTRPERM</code>. The GPU performance counters are kept for administrators by default, so a normal user may not read them. NVIDIA's fix page gives two ways: run <code>sudo ncu ...</code> once, or allow all users with a driver option and a reboot.</p>
{sh('Allow every user to read GPU counters (Ubuntu, from NVIDIA\'s ERR_NVGPUCTRPERM page)', """echo 'options nvidia NVreg_RestrictProfilingToAdminUsers=0' | sudo tee /etc/modprobe.d/nvidia-profiling.conf
sudo update-initramfs -u -k all
sudo reboot
# after the reboot this should show RmProfilingAdminOnly: 0
grep RmProfilingAdminOnly /proc/driver/nvidia/params""")}
<p>On Windows the switch is in the NVIDIA App (System, Advanced, Developer, Manage GPU Performance Counters) or, on older drivers, the NVIDIA Control Panel Developer menu. On a shared cloud machine you may not be allowed to change it, so ask the admin or use <code>nsys</code>, which does not need the counters.</p>
<p><b>Containers.</b> With Docker and the <b>NVIDIA Container Toolkit</b>, a container gets the GPU without installing CUDA on the host. Only the driver lives on the host. The toolkit lives in the image, so you can keep a CUDA 12 and a CUDA 13 project side by side.</p>
{sh('Docker with the NVIDIA Container Toolkit (Ubuntu)', """sudo apt-get install -y nvidia-container-toolkit
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker
sudo docker run --rm --runtime=nvidia --gpus all ubuntu nvidia-smi""", out='The same nvidia-smi table as on the host: the container sees the GPU.')}
{deep('which image', '<p>NVIDIA publishes <code>nvidia/cuda</code> images in three flavours: base (runtime only), runtime (plus libraries) and devel (plus nvcc and headers). Build in a devel image and ship in a runtime image to keep it small. Pick the tag that matches your toolkit and operating system from the image page.</p>')}
''', kw=['Nsight Systems', 'Nsight Compute', 'nsys', 'ncu', 'ERR_NVGPUCTRPERM', 'NVreg_RestrictProfilingToAdminUsers', 'Docker', 'NVIDIA Container Toolkit'])

K.lesson('nogpu', 'Learning with no GPU, and renting a big one', f'''
<p>You can learn most of this course with no GPU at all. Two tools help.</p>
<p><b>1. The Numba simulator.</b> Numba runs Python kernels on the GPU. Set the environment variable <code>NUMBA_ENABLE_CUDASIM=1</code> before importing it and the same kernel runs on the CPU instead, one thread after another. It is slow, but indexing, shared memory, barriers and printing all behave like the real thing, so it is perfect for checking your logic. The built-in CUDA target of Numba is deprecated, and new work goes into NVIDIA's <code>numba-cuda</code> package. Install it with <code>pip install numba-cuda</code>. Your code still says <code>from numba import cuda</code>.</p>
{local('Run a CUDA kernel on the CPU with the Numba simulator', """import os
os.environ["NUMBA_ENABLE_CUDASIM"] = "1"   # must be set before importing numba
from numba import cuda
import numpy as np

@cuda.jit
def add(a, b, c):
    i = cuda.grid(1)
    if i < c.size:
        c[i] = a[i] + b[i]

a = np.arange(8, dtype=np.float32)
b = 2 * a
c = np.zeros_like(a)
add[2, 4](a, b, c)          # 2 blocks of 4 threads, simulated
print(c)                    # [ 0.  3.  6.  9. 12. 15. 18. 21.]""", 'python', 'pip install numba-cuda numpy first. Remove the environment line on a real GPU and the same code runs there.')}
<p><b>2. Compiler Explorer (godbolt.org).</b> Pick the language CUDA C++ and an NVCC compiler. Paste a kernel, add <code>-arch=sm_90</code> to the options, and you see the PTX next to your source, line by line, colour matched. You cannot run the program there, but it is the fastest way to see what <code>#pragma unroll</code> or <code>__restrict__</code> does to the code.</p>
<p><b>3. Renting a big GPU.</b> When you need an A100, H100 or B200, cloud providers rent them by the hour. Stop the machine when you finish, because a forgotten machine bills all night. Chapter 1.4 works out the cost of a job. A good habit: develop and test on Colab or a small card, then rent the big GPU only for the timed run.</p>
{code('fit')}
{steps('A no GPU study plan for one week', [
    'Read a chapter here and step through its animations.',
    'Write the kernel in Python with Numba and run it with NUMBA_ENABLE_CUDASIM=1 to check the indices.',
    'Paste the CUDA C version into Compiler Explorer to see that it compiles and to read the PTX.',
    'Once a week open Colab with a T4 and time the real thing.'])}
{nb('01-first-kernel.ipynb', 'Notebook: your first kernel in Colab', 'Checks the GPU, installs numba-cuda if needed, and runs vector add on the GPU or the simulator.')}
''', kw=['NUMBA_ENABLE_CUDASIM', 'simulator', 'numba-cuda', 'Compiler Explorer', 'godbolt', 'PTX', 'cloud GPU'])

K.lesson('levels', 'From intuition to research', f'''
{ladder(
    '<p>A GPU needs a driver to talk to the computer and a compiler to turn your code into its language. Colab lends you one for free, and a simulator lets you practise with none.</p>',
    '<p>Driver at least 525 for CUDA 12.x and 580 for 13.x. nvidia-smi shows the driver and the newest CUDA it can run, nvcc --version shows the toolkit. Build with -arch=sm_XY for your GPU (sm_75 on a T4).</p>',
    '<p>Fat binaries: <code>-gencode arch=compute_75,code=sm_75</code> plus <code>code=compute_90</code> packs SASS for the T4 and PTX that newer GPUs can compile on first run. Containers pin a toolkit per project, and the driver on the host stays the only shared piece.</p>',
    '<p>On clusters a module system (<code>module load cuda/12.9</code>) picks a toolkit, and jobs request GPUs through Slurm. Reproducible results also pin the driver, the library versions and the GPU clocks, because profiler numbers move with each.</p>')}
''', kw=['ladder', 'fat binary', '-gencode', 'containers', 'Slurm'])

K.quiz('e', 'Which command shows the driver version and the GPU name?', ['nvcc --version', 'nvidia-smi', 'gcc --version', 'pip list'], 1, 'The system management tool.', 'nvidia-smi.')
K.quiz('e', 'In Colab, where do you choose a GPU?', ['File, Settings', 'Runtime, Change runtime type', 'Tools, GPU', 'It is always on'], 1, 'The runtime decides the machine.', 'Runtime, Change runtime type, T4 GPU.')
K.quiz('e', 'Which -arch flag matches a Colab T4?', ['sm_70', 'sm_75', 'sm_80', 'sm_90'], 1, 'Compute capability 7.5.', 'sm_75.')
K.quiz('e', 'What does %%writefile hello.cu do in a notebook cell?', ['Compiles the file', 'Saves the rest of the cell as hello.cu', 'Runs the file', 'Deletes the file'], 1, 'A cell magic.', 'It writes the cell text to a file.')
K.quiz('m', 'The CUDA Version at the top right of nvidia-smi is', ['The installed toolkit', 'The newest CUDA the driver can run', 'The GPU compute capability', 'The nvcc version'], 1, 'It comes from the driver.', 'It can differ from nvcc --version.')
K.quiz('m', 'Driver 550 and toolkit 13.0. What happens?', ['Works', 'Fails: 13.x needs driver 580 or newer', 'Works only on Windows', 'Works only for sm_75'], 1, 'Minimum for 13.x.', 'Update the driver or use 12.x.')
K.quiz('m', 'In WSL2 you should install', ['A Linux NVIDIA driver inside WSL', 'Only the Windows driver, and the cuda-toolkit package inside WSL', 'No driver at all', 'The cuda-drivers package'], 1, 'NVIDIA\'s WSL guide.', 'The Windows driver serves WSL.')
K.quiz('m', 'NUMBA_ENABLE_CUDASIM=1 makes Numba', ['Use two GPUs', 'Run kernels on the CPU, one thread after another', 'Compile to PTX only', 'Profile kernels'], 1, 'Simulator.', 'Good for checking logic without a GPU.')
K.quiz('h', 'ncu prints ERR_NVGPUCTRPERM. The cause is', ['No GPU', 'Performance counters are limited to admin users', 'Wrong -arch', 'Out of memory'], 1, 'Permissions.', 'Run with sudo or set NVreg_RestrictProfilingToAdminUsers=0.')
K.quiz('h', 'Which GPU can CUDA 13.0 no longer compile for?', ['T4 (7.5)', 'A100 (8.0)', 'V100 (7.0)', 'H100 (9.0)'], 2, 'Volta was dropped.', 'Use CUDA 12.x for Volta, Pascal and Maxwell.')
K.quiz('h', '"no kernel image is available for execution on the device" usually means', ['The kernel has a bug', 'The binary has no SASS or PTX the GPU can use', 'The GPU is busy', 'The driver is too new'], 1, 'Wrong target.', 'Rebuild with the right -arch.')
K.quiz('x', 'Which is true of a Docker container with the NVIDIA Container Toolkit?', ['The container needs its own driver', 'The host driver is shared, the toolkit lives in the image', 'GPUs cannot be used in containers', 'Only CUDA 12 works'], 1, 'Driver on the host.', 'So images can pin different toolkits.')
K.quiz('x', 'cudaRuntimeGetVersion returns 12090. The runtime is', ['1.209', '12.9', '120.9', '12.09'], 1, '1000 × major + 10 × minor.', '12.9.')
K.quiz('x', 'Why add code=compute_90 next to code=sm_75 in -gencode?', ['It makes the T4 faster', 'It packs PTX so newer GPUs can compile the kernel on first run', 'It is required by Colab', 'It turns on tensor cores'], 1, 'PTX is forward compatible.', 'The driver compiles PTX just in time.')

K.calc('e', 'Compute capability 8.6. Which sm number do you pass to nvcc?', '86', 'Drop the dot.',
       ['8.6 → 86.', '-arch=sm_86.', eq('86')], check=86)
K.calc('e', 'cudaDriverGetVersion returns 12040. Major version?', '12', '⌊12040 ÷ 1000⌋.',
       ['12040 ÷ 1000 = 12.04.', 'Take the whole part.', eq('12')], check=12040 // 1000)
K.calc('e', 'The same 12040: minor version?', '4', '(12040 mod 1000) ÷ 10.',
       ['12040 mod 1000 = 40.', '40 ÷ 10 = 4.', eq('CUDA 12.4')], check=(12040 % 1000) // 10)
K.calc('e', 'hello<<<2, 4>>>() prints one line per thread. How many lines?', '8', 'Blocks × threads.',
       ['2 blocks.', '4 threads each.', eq('8')], check=8)
K.calc('m', 'nvidia-smi shows 15360MiB on a T4. In GiB?', '15', '1024 MiB per GiB.',
       ['15360 ÷ 1024.', '= 15.', eq('15 GiB')], check=15360 / 1024)
K.calc('m', 'Three float32 arrays of 200 million elements. GiB needed? (two decimals)', '2.24', 'n × 4 × 3 ÷ 2³⁰.',
       ['200,000,000 × 4 = 800,000,000 bytes per array.', '× 3 = 2,400,000,000 bytes.', eq('÷ 1,073,741,824 = 2.24 GiB')], check=200_000_000 * 4 * 3 / 2**30, tol=0.01)
K.calc('m', 'Your driver is 570. How many versions below the CUDA 13 minimum is it?', '10', '580 − 570.',
       ['13.x needs 580.', '580 − 570.', eq('10, so a 12.x toolkit is the choice until you update')], check=10)
K.calc('m', 'deviceQuery: 40 SMs, max 1024 threads per block. Blocks of 1024 for 1,000,000 threads?', '977', '⌈10⁶ ÷ 1024⌉.',
       ['1,000,000 ÷ 1024 = 976.56.', 'Round up.', eq('977 blocks')], check=-(-1_000_000 // 1024))
K.calc('h', 'A T4 has 40 SMs of 64 FP32 cores. Total FP32 cores?', '2560', '40 × 64.',
       ['40 SMs.', '64 each.', eq('2560')], check=2560)
K.calc('h', 'A program prints the T4 power cap 70 W while nvidia-smi shows 9 W in use. Share of the cap, percent? (one decimal)', '12.9', '9 ÷ 70.',
       ['9 ÷ 70 = 0.1286.', '× 100.', eq('12.9 percent: the GPU is idle (P8)')], check=100 * 9 / 70, tol=0.05)
K.calc('h', 'An L2 of 4194304 bytes. In KiB as deviceQuery prints it?', '4096', '÷ 1024.',
       ['4,194,304 ÷ 1024.', '= 4096.', eq('4096 KiB = 4 MiB')], check=4194304 // 1024)
K.calc('x', 'A fat binary packs SASS for sm_75, sm_80, sm_86 and sm_90 plus one PTX. How many device code images?', '5', '4 SASS + 1 PTX.',
       ['One SASS per -gencode code=sm_XY.', 'Plus code=compute_90.', eq('5')], check=5)
K.calc('x', 'A rented H100 bills by the second. 37 minutes of runtime is what share of an hour, percent? (one decimal)', '61.7', '37 ÷ 60.',
       ['37 ÷ 60 = 0.6167.', '× 100.', eq('61.7 percent of the hourly price')], check=100 * 37 / 60, tol=0.05)

K.assign('arch', 'e', 'The nvcc flag for a compute capability',
         '<p>Write <code>arch_flag(cc)</code> that turns a compute capability string such as <code>"7.5"</code> into the nvcc flag <code>"-arch=sm_75"</code>.</p>',
         '''
def arch_flag(cc):
    # your code here
    pass
''', [("arch_flag('7.5')", '-arch=sm_75'), ("arch_flag('9.0')", '-arch=sm_90'), ("arch_flag('12.0')", '-arch=sm_120'), ("arch_flag('10.0')", '-arch=sm_100')],
         '''
def arch_flag(cc):
    major, minor = cc.split('.')
    return '-arch=sm_' + major + minor
''', 'Split on the dot and join the two parts.', '<p>12.0 becomes sm_120 and 10.0 becomes sm_100, not sm_12 or sm_10.</p>')
K.assign('compat', 'm', 'Can this driver run this toolkit?',
         '<p>Write <code>can_run(driver, toolkit)</code>. driver is a number such as 550.54, toolkit a string such as "13.0". Use minor version compatibility: 12.x needs driver 525 or newer, 13.x needs 580 or newer. Return True or False, and False for any other major version.</p>',
         '''
def can_run(driver, toolkit):
    # your code here
    pass
''', [("can_run(550.54, '13.0')", False), ("can_run(580.65, '13.0')", True), ("can_run(525.6, '12.1')", True), ("can_run(520.0, '12.0')", False), ("can_run(600, '11.8')", False)],
         '''
def can_run(driver, toolkit):
    need = {12: 525, 13: 580}.get(int(toolkit.split('.')[0]))
    return need is not None and driver >= need
''', 'Look up the minimum by the major version.', '<p>Inside one major family a newer minor toolkit runs on the family minimum driver, though some new features may need the newer driver.</p>')
K.assign('version', 'm', 'Decode a CUDA version number',
         '<p>Write <code>decode(v)</code> for the integer that cudaRuntimeGetVersion returns (1000 × major + 10 × minor). Return a string like <code>"12.4"</code>.</p>',
         '''
def decode(v):
    # your code here
    pass
''', [("decode(12040)", '12.4'), ("decode(13000)", '13.0'), ("decode(12090)", '12.9'), ("decode(11080)", '11.8')],
         '''
def decode(v):
    return f"{v // 1000}.{(v % 1000) // 10}"
''', 'Integer division and remainder.', '<p>The last digit is kept for patch numbers and is 0 in these values.</p>')

K.must('The stack', 'GPU, then driver (nvidia-smi), then toolkit (nvcc --version), then your program built for sm_XY.')
K.must('Driver rule', 'CUDA 12.x needs driver 525 or newer, CUDA 13.x needs 580 or newer. CUDA 13 builds for Turing (7.5) and later only.')
K.must('Colab', 'Runtime, Change runtime type, T4. %%writefile file.cu, then !nvcc -arch=sm_75 file.cu -o app and !./app.')
K.must('WSL2', 'Windows driver only, then the cuda-toolkit-X-Y package inside Ubuntu. Never a Linux driver inside WSL.')
K.must('Profiler permission', 'ERR_NVGPUCTRPERM: run ncu with sudo or set options nvidia NVreg_RestrictProfilingToAdminUsers=0 and reboot.')
K.must('No GPU', 'NUMBA_ENABLE_CUDASIM=1 runs Numba kernels on the CPU. godbolt.org shows nvcc PTX in the browser.')

T = K.topic(
    slug='gpu-lab', topic='gpu-lab', step=(2, 'The CUDA programming model', 'gpu-model', 'Write and launch kernels, index threads in 1, 2 and 3 dimensions, and see how warps and SMs run them and how many fit.', 'College'),
    title='Set up your GPU lab', short='GPU lab setup', badge='2.1', minutes=45, added='2026-12-24',
    lead='Get a GPU in Colab in one minute, read nvidia-smi and nvcc --version, install CUDA on Linux, WSL2 or Windows, fix the profiler permission error, use Docker, and learn with no GPU at all.',
    desc='Colab T4 runtime, %%writefile and !nvcc -arch=sm_75, reading nvidia-smi, driver against toolkit versions (CUDA 12.x and 13.x as of December 2026), Linux, WSL2 and Windows installs, deviceQuery, Nsight install, ERR_NVGPUCTRPERM, Docker with the NVIDIA Container Toolkit, the Numba simulator and Compiler Explorer.',
    summary='Colab, nvidia-smi, driver and toolkit compatibility, local installs, profilers, containers and learning without a GPU.',
    keywords=['setup', 'install', 'Colab', 'nvidia-smi', 'nvcc', 'WSL2', 'driver', 'CUDA 13', 'simulator', 'Docker'],
    recap='<p>Start in Colab with a T4, check nvidia-smi and nvcc --version, keep the driver new enough for the toolkit, build with the right -arch, and use the simulator when no GPU is near.</p>')
