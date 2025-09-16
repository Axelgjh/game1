import hashlib
import base58
import time
import random
import multiprocessing as mp

chars = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"

def calculate_checksum(data):
    hash1 = hashlib.sha256(data).digest()
    hash2 = hashlib.sha256(hash1).digest()
    return hash2[:4]

def generate_random_wif(wif_template, missing_positions):
    fixed_template = list(wif_template)
    random_chars = ''.join(random.choices(chars, k=len(missing_positions)))

    for idx, char in zip(missing_positions, random_chars):
        fixed_template[idx] = char

    return "".join(fixed_template)

def validate_wif(candidate_wif):
    try:
        decoded = base58.b58decode(candidate_wif)
        version_byte = decoded[:1]
        private_key = decoded[1:-4]
        checksum = decoded[-4:]

        return checksum == calculate_checksum(version_byte + private_key)
    except:
        return False

def worker(wif_template, missing_positions, output_file, attempts_counter, speed_counter, last_wif):
    batch_size = 1000000  

    while True:
        candidates = [generate_random_wif(wif_template, missing_positions) for _ in range(batch_size)]

        with attempts_counter.get_lock():
            attempts_counter.value += batch_size
        with speed_counter.get_lock():
            speed_counter.value += batch_size  

        last_wif.value = candidates[0].encode()  

        for candidate_wif in candidates:
            if validate_wif(candidate_wif):
                print(f"\n✅ Valid WIF Found: {candidate_wif}")

                with open(output_file, 'a') as f:
                    f.write(candidate_wif + '\n')

def display_speed(attempts_counter, speed_counter, last_wif, total_combinations):
    while True:
        time.sleep(10)
        with speed_counter.get_lock():
            speed = speed_counter.value
            speed_counter.value = 0  
        with attempts_counter.get_lock():
            attempts = attempts_counter.value

        print(f"\r🚀 Speed: {speed:,.0f} attempts/sec | Total Attempts: {attempts:,.0f} / {total_combinations:,.0f} | Last WIF: {last_wif.value.decode()}", end='', flush=True)

def main():
    wif_template = input("Enter the WIF template with '*' for missing characters: ").strip()
    output_file = 'found.txt'
    missing_positions = [i for i, c in enumerate(wif_template) if c == '*']
    
    total_combinations = len(chars) ** len(missing_positions)
    print(f"\n🔄 Starting Recovery with {mp.cpu_count()} CPU Cores...")
    print(f"🧮 Total Possible Combinations: {total_combinations:,.0f}\n")

    attempts_counter = mp.Value('d', 0.0)  
    speed_counter = mp.Value('d', 0.0)
    last_wif = mp.Array('c', 52)  

    processes = []
    speed_process = mp.Process(target=display_speed, args=(attempts_counter, speed_counter, last_wif, total_combinations))
    speed_process.daemon = True
    speed_process.start()

    for _ in range(mp.cpu_count()):
        p = mp.Process(target=worker, args=(wif_template, missing_positions, output_file, attempts_counter, speed_counter, last_wif))
        p.daemon = True
        p.start()
        processes.append(p)

    for p in processes:
        p.join()

if __name__ == "__main__":
    main()
