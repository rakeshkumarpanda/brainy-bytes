# 5.2 AWS, Azure and GCP for FDEs
# Example "cloudports" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# One small interface, three stub adapters. The app calls the interface, the adapter knows the provider.
# No SDK is imported here: each adapter prints the call it would make, so you can read the differences.
class ObjectStore:
    def put(self, key, data):
        raise NotImplementedError

class S3Store(ObjectStore):
    def __init__(self, bucket, region):
        self.bucket, self.region = bucket, region
    def put(self, key, data):
        return f"s3.put_object(Bucket='{self.bucket}', Key='{key}', Body=<{len(data)} bytes>)  region {self.region}"

class BlobStore(ObjectStore):
    def __init__(self, account, container):
        self.account, self.container = account, container
    def put(self, key, data):
        return f"BlobClient('https://{self.account}.blob.core.windows.net', '{self.container}', '{key}').upload_blob(<{len(data)} bytes>)"

class GcsStore(ObjectStore):
    def __init__(self, bucket):
        self.bucket = bucket
    def put(self, key, data):
        return f"storage.Client().bucket('{self.bucket}').blob('{key}').upload_from_string(<{len(data)} bytes>)"

def make_store(settings):
    kind = settings["provider"]
    if kind == "aws":
        return S3Store(settings["bucket"], settings["region"])
    if kind == "azure":
        return BlobStore(settings["account"], settings["container"])
    if kind == "gcp":
        return GcsStore(settings["bucket"])
    raise ValueError(f"unknown provider {kind}")

CUSTOMERS = {
    "a made up bank": {"provider": "aws", "bucket": "acme-fde-data", "region": "eu-central-1"},
    "a made up insurer": {"provider": "azure", "account": "contosofde", "container": "reports"},
    "a made up retailer": {"provider": "gcp", "bucket": "shopco-fde-data"},
}
report = b"weekly summary, 100 rows"
for name, settings in CUSTOMERS.items():
    store = make_store(settings)
    print(f"{name:20s} {type(store).__name__:9s} {store.put('reports/week-01.csv', report)}")
