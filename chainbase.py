# https://genesis.chainbase.com/referral?referral_code=96QTQ6SGM
import sys
from curl_cffi.requests import AsyncSession
import asyncio
from loguru import logger
from eth_account.messages import encode_defunct
from web3 import AsyncWeb3
from eth_account import Account
import csv
import json as js

logger.remove()
logger.add(
    sys.stdout,
    colorize=True,
    format="<g>{time:HH:mm:ss:SSS}</g> | <c>{level}</c> | <level>{message}</level>",
)

Account.enable_unaudited_hdwallet_features()


import random
import string

def random_string_for_entropy(bits):
    # Assuming 96 bits of entropy, 12 characters length (96 bits / 8 = 12 bytes)
    length = bits // 8
    return ''.join(random.choices(string.ascii_letters + string.digits, k=length))

def mTt():
    e = random_string_for_entropy(96)
    if not e or len(e) < 8:
        raise ValueError("Error during nonce creation.")
    return e


import secrets
def generate_nonce():
    # Generate a random string with 96 bits of entropy
    nonce = secrets.token_hex(12)  # 12 bytes = 96 bits
    
    # Check if the nonce is valid
    if not nonce or len(nonce) < 8:
        raise ValueError("Error during nonce creation.")
    
    return nonce

from datetime import datetime

class Chainbase:
    def __init__(
        self,
        ref_code: str = "96QTQ6SGM",
    ) -> None:
        self.headers = {
            
            "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36",
            "origin": "https://genesis.chainbase.com",
            "referer": "https://genesis.chainbase.com/"
        }

        self.http = AsyncSession(
            timeout=60,
            headers=self.headers,
            impersonate="chrome127",
        )

        self.web3 = AsyncWeb3(
            AsyncWeb3.AsyncHTTPProvider(
                "https://testnet.s.chainbase.com"  
            )
        )
        acct, self.mnemonic = Account.create_with_mnemonic()
        self.accountweb3 = self.web3.eth.account.from_key(acct.key.hex())
        self.private_key = acct.key.hex()
        self.ref_code = ref_code
        # nonce self-variable
        self.verifycode = None

    async def login(self):
        try:
            self.headers.update({
                        ":path": f"/twm/v1/sign-in/message?address={self.accountweb3.address}"
                    })
            res = await self.http.get(
                f"https://api.chainbase.com/twm/v1/sign-in/message?address={self.accountweb3.address}",
                headers=self.headers
                
            )
            self.verifycode = res.json()["verify_message"]
            logger.success(f"Success to get veiryfy_code: {self.verifycode}")
            return res.json()["verify_message"]
        except Exception as e:
            logger.error(f"CANNOT process the login with error: {e}")
    
    async def verify(self):
        message = await self.login()

        Nonce = mTt()
        signature = self.accountweb3.sign_message(encode_defunct(text=message))
        issued_at = datetime.utcnow().isoformat(timespec='milliseconds') + "Z"
        try:
            self.headers.update({
                ":path": "/twm/v1/sign-in"
            })
            json_data = {
                "message": f"genesis.chainbase.com wants you to sign in with your Ethereum account:\n{self.accountweb3.address}\n\n{self.verifycode}\n\nURI: https://genesis.chainbase.com\nVersion: 1\nChain ID: 2233\nNonce: {Nonce}\nIssued At: {issued_at}",
                "signature": f"{signature.signature.hex()}"
            }

            res = await self.http.post(
                "https://api.chainbase.com/twm/v1/sign-in",
                headers=self.headers,
                json = json_data
            )

            logger.success(res.text)
            return res.text
        except Exception as e:
            logger.error(f"CANNOT process the verify with error: {e}")

    
    async def referall(self):
        data = await self.verify()
        try:
            data_load = js.loads(data)
            token = data_load["token"]
            self.headers.update[{
                ":path": "/twm/v1/points/inviter",
                "authorization": f"Bearer {token}"
            }]
            json_data = {
                "referral_code": f"{self.ref_code}"
            }
            res = await self.http.post(
                "https://api.chainbase.com/twm/v1/points/inviter",
                    headers=self.headers,
                    json = json_data
                    )
            
            status = res.json()["invited"]
            logger.success(f"Status referral: {status}")
            return res.text
        except Exception as e:
            logger.error(f"Error in ref: {e}")


    #Chat with AI
    async def connect_chat(self):
        try:
            await self.referall()
            self.headers.pop("authorization")
            self.headers.update({
                    "path": f"/twm/v1/sign-in/message?address={self.accountweb3.address}",
                    "origin": "https://theiachat.chainbase.com",
                    "referer": "https://theiachat.chainbase.com/"
            })
            res = await self.http.get(
                f"https://api.chainbase.com/twm/v1/sign-in/message?address={self.accountweb3.address}",
                headers=self.headers
                )
            self.verifycode = res.json()["verify_message"]
            logger.success(f"Success to get veiryfy_code: {self.verifycode}")
            return res.json()["verify_message"]
        except Exception as e:
            logger.error(f"CANNOT process the login with error: {e}")        

    async def verify_chat(self):
        message = await self.login()
        Nonce = generate_nonce()
        signature = self.accountweb3.sign_message(encode_defunct(text=message))
        issued_at = datetime.utcnow().isoformat(timespec='milliseconds') + "Z"
        try:
            self.headers.update({
                ":path": "/twm/v1/sign-in"
            })
            json_data = {
                "message": f"genesis.chainbase.com wants you to sign in with your Ethereum account:\n{self.accountweb3.address}\n\n{self.verifycode}\n\nURI: https://genesis.chainbase.com\nVersion: 1\nChain ID: 2233\nNonce: {Nonce}\nIssued At: {issued_at}",
                "signature": f"{signature.signature.hex()}"
            }

            res = await self.http.post(
                "https://api.chainbase.com/twm/v1/sign-in",
                headers=self.headers,
                json = json_data
            )

            logger.success(res.text)
            return res.text
        except Exception as e:
            logger.error(f"CANNOT process the verify with error: {e}")      
        

        




