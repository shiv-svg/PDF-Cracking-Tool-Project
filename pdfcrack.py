import itertools
import pikepdf
from tqdm import tqdm
import string
from concurrent.futures import ThreadPoolExecutor, as_completed
import argparse

def generate_passwords(chars, min_length, max_length):
    for length in range(min_length, max_length + 1):
        for password in itertools.product(chars, repeat=length):
            yield ''.join(password)

def load_wordlist(wordlist_file):
    with open(wordlist_file, 'r') as file:
        for line in file:
            yield line.strip()

def try_password(pdf_file, password):
    try:
        with pikepdf.open(pdf_file, password=password) as pdf:
            return password
    except pikepdf._core.PasswordError:
        return None
    

def decrypt_pdf(pdf_file, passwords, total_passwords, max_workers=4):
    with tqdm(total=total_passwords, desc="Decrypting the target PDF") as pbar:
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_passwords = {executor.submit(try_password, pdf_file, pwd): pwd for pwd in passwords}

            
            for future in tqdm(as_completed(future_to_passwords), total=total_passwords):
                password = future_to_passwords[future]
                if future.result():
                    return  future.result()
                pbar.update(1)
    print('Unable to decrypt the PDF with the provided passwords. Password not found.')
    return None

if __name__ == "__main__":

    parser = argparse.ArgumentParser(description="PDF Password Cracker")
    parser.add_argument("pdf_file", help="Path to the encrypted PDF file")
    parser.add_argument('-w', '--wordlist', help="Path to the wordlist file", default=None)
    parser.add_argument('-g', '--generate', action='store_true', help="Generate passwords instead of using a wordlist")
    parser.add_argument('-min', '--min_length', type=int, default=1, help="Minimum password length for generation")
    parser.add_argument('-max', '--max_length', type=int, default=4, help="Maximum password length for generation")
    parser.add_argument('-c', '--chars', type=str, help="Characters to use for password generation", default=string.ascii_letters + string.digits + string.punctuation)
    parser.add_argument('--max_workers', type=int, default=4, help="Maximum number of worker threads")

    args = parser.parse_args()

    if args.generate:
        passwords = list(generate_passwords(args.charset, args.min_length, args.max_length))
        total_passwords = sum(1 for _ in generate_passwords(args.chars, args.min_length, args.max_length))
    elif args.wordlist:
        passwords = list(load_wordlist(args.wordlist))
        total_passwords = sum(1 for _ in load_wordlist(args.wordlist))
    else:
        print("Please provide either a --wordlist file or use the --generate option.")
        exit(1)

    found_password = decrypt_pdf(args.pdf_file, passwords, total_passwords, args.max_workers)
    if found_password:
        print(f"Password cracked with: {found_password}")
    else:
        print("Unable to crack PDF. Password not found.")