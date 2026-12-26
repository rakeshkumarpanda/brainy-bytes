# 5.1 Logs, Kafka and brokers
# Program "brokers.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Starts and stops a small family of Kafka servers on this machine. The other programs import it.
import os, shutil, signal, subprocess, tempfile, time

HOME = os.environ.get("SD_KAFKA_HOME", os.path.expanduser("~/kafka"))
PORTS = [int(p) for p in os.environ.get("SD_KAFKA_PORTS", "9192 9193 9194 9195 9196 9197").split()]
ENV = dict(os.environ, KAFKA_HEAP_OPTS="-Xmx384m -Xms128m")

class Family:
    def __init__(self, roles):
        """roles: {1: 'controller', 2: 'broker', 3: 'broker,controller'}"""
        self.dir, self.roles, self.proc = tempfile.mkdtemp(prefix="kafka-family-"), roles, {}
        self.port = {n: PORTS[i] for i, n in enumerate(roles)}
        self.cport = {n: PORTS[i + 3] for i, n in enumerate(roles)} if len(roles) < 4 else {n: PORTS[i] for i, n in enumerate(roles)}
        voters = ",".join(f"{n}@127.0.0.1:{self.cport[n]}" for n in roles if "controller" in roles[n])
        for n, role in roles.items():
            listeners = [f"PLAINTEXT://127.0.0.1:{self.port[n]}"] * ("broker" in role)
            listeners += [f"CONTROLLER://127.0.0.1:{self.cport[n]}"] * ("controller" in role)
            with open(self.conf(n), "w") as f:
                f.write(f"process.roles={role}\nnode.id={n}\ncontroller.quorum.voters={voters}\n"
                        f"listeners={','.join(listeners)}\ncontroller.listener.names=CONTROLLER\n"
                        f"log.dirs={self.dir}/data-{n}\ncontrolled.shutdown.enable=false\n")
            self.tool("kafka-storage.sh", "format", "-t", "c3lzdGVtZGVzaWduMTIzNA", "-c", self.conf(n))
        for n in roles:
            self.start(n)
        for n in roles:
            self.ready(n)

    def conf(self, n):
        return f"{self.dir}/server-{n}.properties"

    def tool(self, name, *args):
        r = subprocess.run([f"{HOME}/bin/{name}", *args], capture_output=True, text=True, env=dict(ENV, LOG_DIR=self.dir))
        if r.returncode:
            raise RuntimeError(r.stdout + r.stderr)
        return r.stdout

    def start(self, n):
        out = open(f"{self.dir}/out-{n}.log", "w")
        self.proc[n] = subprocess.Popen([f"{HOME}/bin/kafka-server-start.sh", self.conf(n)], stdout=out, stderr=out,
                                        env=dict(ENV, LOG_DIR=f"{self.dir}/logs-{n}"))

    def ready(self, n):
        while "Kafka Server started" not in open(f"{self.dir}/out-{n}.log").read():
            time.sleep(0.2)

    def kill(self, n):
        self.proc.pop(n).send_signal(signal.SIGKILL)      # like pulling the plug

    def address(self):
        return ",".join(f"127.0.0.1:{self.port[n]}" for n in self.roles if "broker" in self.roles[n])

    def close(self):
        for n in list(self.proc):
            self.kill(n)
        shutil.rmtree(self.dir, ignore_errors=True)

if __name__ == "__main__":
    family = Family({1: "broker,controller"})
    print("a Kafka server is ready at", family.address())
    family.close()
    print("stopped, and its files are gone")
