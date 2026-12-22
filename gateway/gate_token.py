import hashlib, os
salt = open("/data/.gateway/salt").read().strip()
material = "\0".join([salt, os.environ.get("DEEPCODE_PASSWORD", ""), os.environ.get("DEEPCODE_ACCESS_TOKEN", "")])
print(hashlib.sha256(material.encode()).hexdigest())
