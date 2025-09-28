import os
import sys
import secrets
import random
import asyncio
import time
from datetime import datetime, timezone
from curl_cffi.requests import AsyncSession
from loguru import logger
from eth_account.messages import encode_defunct
from web3 import AsyncWeb3
from eth_account import Account
from random_username.generate import generate_username
from urllib.parse import urlparse, parse_qs

logger.remove()
logger.add(
    sys.stdout,
    colorize=True,
    format="<g>{time:HH:mm:ss:SSS}</g> | <c>{level}</c> | <level>{message}</level>",
)


class Twitter:
    def __init__(self, auth_file="auth_code.txt", hybrid_instance=None):
        self.auth_token = self.load_random_auth_token(auth_file)
        self.hybrid = hybrid_instance

        bearer_token = "Bearer AAAAAAAAAAAAAAAAAAAAANRILgAAAAAAnNwIzUejRCOuH5E6I8xnZz4puTs%3D1Zv7ttfk8LF81IUq16cHjhLTvJu4FA33AGWWjCpTnA"
        default_headers = {
            "authority": "twitter.com",
            "origin": "https://twitter.com",
            "x-twitter-active-user": "yes",
            "x-twitter-client-language": "en",
            "authorization": bearer_token,
        }
        default_cookies = {"auth_token": self.auth_token}
        self.Twitter = AsyncSession(
            headers=default_headers,
            cookies=default_cookies,
            timeout=120,
        )
        self.auth_code = None

    def load_random_auth_token(self, auth_file):
        """Load a random auth token from a file."""
        try:
            with open(auth_file, "r") as file:
                auth_tokens = [line.strip() for line in file.readlines()]
                if auth_tokens:
                    return random.choice(auth_tokens)
                else:
                    raise ValueError("The auth token file is empty.")
        except FileNotFoundError:
            raise FileNotFoundError(f"Auth token file '{auth_file}' not found.")
        except Exception as e:
            raise Exception(f"An error occurred while loading auth tokens: {e}")

    def get_oauth_params(self, target_link):
        """
        Extract the client_id, state, and code_challenge from the target_link URL.
        """
        try:
            # Parse the target_link to extract the query parameters
            parsed_url = urlparse(target_link)
            query_params = parse_qs(parsed_url.query)

            # Extract the parameters from the parsed query
            client_id = query_params.get('client_id', [None])[0]
            state = query_params.get('state', [None])[0]
            code_challenge = query_params.get('code_challenge', [None])[0]

            # Ensure we successfully retrieved the parameters
            if not client_id or not state or not code_challenge:
                raise ValueError("Missing OAuth parameters in the target_link")

            return client_id, state, code_challenge
        except Exception as e:
            logger.error(f"Failed to extract OAuth parameters: {e}")
            raise e

    async def get_auth_code(self, client_id, state, code_challenge):
        try:
            params = {
                "response_type": "code",
                "client_id": client_id,
                "redirect_uri": "https://api.chainbase.com/twm/v1/user/social/callback?t=x",
                "scope": "tweet.read users.read like.read follows.read offline.access",
                "state": state,
                "code_challenge": code_challenge,
                "code_challenge_method": "plain",
            }
            response = await self.Twitter.get(
                "https://twitter.com/i/api/2/oauth2/authorize", params=params
            )
            if "code" in response.json() and response.json()["code"] == 353:
                self.Twitter.headers.update({"x-csrf-token": response.cookies["ct0"]})
                return await self.get_auth_code(client_id, state, code_challenge)
            elif response.status_code == 429:
                await asyncio.sleep(5)
                return await self.get_auth_code(client_id, state, code_challenge)
            elif "auth_code" in response.json():
                self.auth_code = response.json()["auth_code"]
                return True
            logger.error(f"{self.auth_token} Failed to obtain auth code")
            return False
        except Exception as e:
            logger.error(e)
            return False

    async def twitter_authorize(self, client_id, state, code_challenge):
        try:
            if not await self.get_auth_code(client_id, state, code_challenge):
                return False
            data = {
                "approval": "true",
                "code": self.auth_code,
            }
            response = await self.Twitter.post(
                "https://twitter.com/i/api/2/oauth2/authorize", data=data
            )
            if "redirect_uri" in response.text:
                logger.success(f"Got redirect url: {response.json()['redirect_uri']}")
                return response.json()["redirect_uri"]
            elif response.status_code == 429:
                await asyncio.sleep(5)
                return await self.twitter_authorize(client_id, state, code_challenge)
            logger.error(f"{self.auth_token} Twitter authorization failed")
        except Exception as e:
            logger.error(f"{self.auth_token} Twitter authorization exception: {e}")


class Hybrid:
    def __init__(
        self,
        ref_code: str = "8Q781LNS0",
        private_keys_file: str = "private_keys.txt",
        ua_file: str = "ua.txt",
        twitter_instance=None
    ) -> None:
  
        self.current_proxy = random.choice(self.proxies)
        
        self.user_agents = self.load_user_agents(ua_file)
        self.headers = {
            "User-Agent": random.choice(self.user_agents),
        }

        self.http = AsyncSession(
            timeout=60,
            headers=self.headers,
        )

        self.web3 = AsyncWeb3(
            AsyncWeb3.AsyncHTTPProvider(
                "https://testnet.s.chainbase.com"
            )
        )

        self.private_keys_file = private_keys_file
        self.ref_code = ref_code
        self.accounts = []
        self.token = None
        self.target_link = None

        # Pass the twitter instance
        self.twitter = twitter_instance

    def load_user_agents(self, ua_file: str):
        with open(ua_file, "r") as file:
            user_agents = [line.strip() for line in file.readlines()]
        return user_agents


    def generate_nonce(self):
        nonce = secrets.token_urlsafe(12)
        if not nonce or len(nonce) < 8:
            raise ValueError("Error during nonce creation.")
        return nonce

    def generate_iso_timestamp(self):
        return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'

    def generate_random_username(self):
        username = generate_username(1)[0]
        return username

    def load_private_keys(self):
        with open(self.private_keys_file, "r") as file:
            private_keys = [line.strip() for line in file.readlines()]
            for private_key in private_keys:
                account = self.web3.eth.account.from_key(private_key)
                self.accounts.append(account)

    def store_used_key(self, account):
        """Store used private keys to a file to avoid reuse."""
        with open("WALLETUSED.txt", "a") as file:
            file.write(f"{account.key.hex()}\n")

    def remove_private_key(self, account):
        """Remove a used private key from the private keys file."""
        with open(self.private_keys_file, "r") as file:
            keys = [line.strip() for line in file.readlines()]

        updated_keys = [key for key in keys if key != account.key.hex()]

        with open(self.private_keys_file, "w") as file:
            file.writelines(f"{key}\n" for key in updated_keys)

    async def run(self):
        # Load private keys
        self.load_private_keys()

        account = self.accounts[0]

        # Authenticate account
        nonce = self.generate_nonce()
        res = await self.http.get(
            f"https://genesis.chainbase.com/landing?referral_code={self.ref_code}",
            headers=self.headers,
        )

        logger.info(f"Fetching verification message for address {account.address}")
        res = await self.http.get(f"https://api.chainbase.com/twm/v1/sign-in/message?address={account.address}")
        
        verification_message_json = res.json()
        verify_message = verification_message_json["verify_message"]
        logger.info(f"Verification Message: {verify_message}")

        eth_address = account.address
        issued_at = self.generate_iso_timestamp()
        message = f"""genesis.chainbase.com wants you to sign in with your Ethereum account:
{eth_address}

{verify_message}

URI: https://genesis.chainbase.com
Version: 1
Chain ID: 2233
Nonce: {nonce}
Issued At: {issued_at}"""

        defunct_message = encode_defunct(text=message)
        signed_message = self.web3.eth.account.sign_message(defunct_message, account.key)

        logger.info("Sending signed message to authenticate...")
        res = await self.http.post(
            "https://api.chainbase.com/twm/v1/sign-in",
            headers={
                "accept": "application/json, text/plain, */*",
                "content-type": "application/json",
                "origin": "https://genesis.chainbase.com",
                "referer": "https://genesis.chainbase.com/",
            },
            json={
                "message": message,
                "signature": signed_message.signature.hex()
            }
        )

        response_json = res.json()
        self.token = response_json.get('token')
        
        if not self.token:
            logger.error("Authentication failed.")
            return
        
        logger.info("Sending inviter request...")
        inviter_headers = {
            "authorization": f"Bearer {self.token}",
            "user-agent": random.choice(self.user_agents),
        }

        json_payload = {
            "referral_code": self.ref_code
        }

        res = await self.http.post(
            "https://api.chainbase.com/twm/v1/points/inviter",
            headers=inviter_headers,
            json=json_payload
        )

        response_json = res.json()
        logger.info(f"Inviter Response JSON")

        if 'id' in response_json:
            logger.info("Proceeding to submit tasks...")
            task_ids = [
                "0190ba85-4ab7-73ce-b89f-80c288cfc16e",
                "0190b596-3267-74e5-861b-9bf71e21fb48",
                "0190ba85-4ab7-7788-adc0-fda3b956f4ab"
            ]

            for task_id in task_ids:
                task_payload = {
                    "task_id": task_id
                }
                await self.http.post(
                    "https://api.chainbase.com/twm/v1/points/task/submit",
                    headers=inviter_headers,
                    json=task_payload
                )
                logger.info(f"Task {task_id} Submission Response")
                await asyncio.sleep(1)

            logger.info("Requesting reputation...")
            await self.http.get(
                "https://api.chainbase.com/twm/v1/points/reputation",
                headers=inviter_headers,
            )

            logger.info("Updating user details...")
            random_nick = self.generate_random_username()
            res = await self.http.get(
                "https://api.chainbase.com/twm/v1/user/current",
                headers=inviter_headers,
            )

            user_data_json = res.json()

            if 'id' in user_data_json:
                updated_data = {
                    "id": user_data_json.get("id"),
                    "address": user_data_json.get("address"),
                    "nickname": random_nick,
                    "avatar": user_data_json.get("avatar", ""),
                    "retain_data": user_data_json.get("retain_data", True),
                    "created_at": user_data_json.get("created_at"),
                    "updated_at": user_data_json.get("updated_at"),
                    "referral_code": user_data_json.get("referral_code"),
                    "invited": user_data_json.get("invited", True)
                }

                await self.http.put(
                    "https://api.chainbase.com/twm/v1/user",
                    headers=inviter_headers,
                    json=updated_data
                )
                logger.info("User data updated.")

                res = await self.http.get(
                    "https://api.chainbase.com/twm/v1/user/social/twitter/link",
                    headers=inviter_headers,
                )
                response_json = res.json()

                self.target_link = response_json.get("target_link")
                logger.info(f"Target Link saved to Hybrid class: {self.target_link}")
                
                # Access OAuth parameters from Twitter instance
                client_id, state, code_challenge = self.twitter.get_oauth_params(self.target_link)
                
                if await self.twitter.get_auth_code(client_id, state, code_challenge):
                    return await self.twitter.twitter_authorize(
                        client_id=client_id, state=state, code_challenge=code_challenge
                    )
                res = await self.http.get(
                    "https://api.chainbase.com/twm/v1/user/current",
                    headers=inviter_headers,
                )
                response_json = res.json()
                logger.info(f"Fetching verification message for address {response_json}")

            else:
                logger.warning("Failed to retrieve user data.")
        else:
            logger.warning(f"Referral code already used for account {account.address}, storing key and removing it from the private key list...")
            self.store_used_key(account)
            self.remove_private_key(account)


async def main():
    twitter = Twitter()  # Create a Twitter instance first
    hybrid = Hybrid(twitter_instance=twitter)  # Pass the Twitter instance to Hybrid
    await hybrid.run()


if __name__ == "__main__":
    asyncio.run(main())
