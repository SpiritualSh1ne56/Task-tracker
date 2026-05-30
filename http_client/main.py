import requests
import getpass
import json
from pathlib import Path


class APIClient:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.token = None
        self.credentials_file = Path.home() / ".railtask_api_creds"

    def save_credentials(self, username: str, password: str):
        self.session.headers.update({"Authorization": f"Token {self.token}"})
        data = {"username": username, "token": self.token}
        with open(self.credentials_file, "w") as f:
            json.dump(data, f)

    def load_credentials(self) -> dict | None:
        if self.credentials_file.exists():
            with open(self.credentials_file, "r") as f:
                return json.load(f)
        return None

    def login(self, username: str | None = None, password: str | None = None) -> bool:
        if username is None:
            username = input("Username: ")
        if password is None:
            password = getpass.getpass("Password: ")

        response = self.session.post(
            f"{self.base_url}/api/auth/login/",
            json={"username": username, "password": password},
        )
        if response.status_code == 200:
            data = response.json()
            self.token = data.get("token")
            if self.token:
                self.session.headers.update({"Authorization": f"Token {self.token}"})
                self.save_credentials(username, password)
                print("Login successful!")
                return True
        print(f"Login failed: {response.status_code}")
        return False

    def restore_session(self) -> bool:
        creds = self.load_credentials()
        if creds:
            self.token = creds.get("token")
            self.session.headers.update({"Authorization": f"Token {self.token}"})
            if self.check_auth():
                print("Session restored.")
                return True
        return False

    def check_auth(self) -> bool:
        response = self.session.get(f"{self.base_url}/api/auth/check/")
        return response.status_code == 200

    def get(self, endpoint: str) -> requests.Response:
        return self.session.get(f"{self.base_url}/{endpoint.lstrip('/')}")

    def post(self, endpoint: str, data=None, json=None) -> requests.Response:
        return self.session.post(f"{self.base_url}/{endpoint.lstrip('/')}", data=data, json=json)

    def get_user_tasks(self) -> requests.Response:
        return self.get("users/tasks/")

    def reset_team_invite_code(self, team_id: int) -> requests.Response:
        return self.post(f"teams/{team_id}/reset-invite-code/")

    def logout(self):
        if self.credentials_file.exists():
            self.credentials_file.unlink()
        self.token = None
        self.session.headers.pop("Authorization", None)


class CLI:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.client = APIClient(base_url)
        self.commands = {
            "login": self.cmd_login,
            "logout": self.cmd_logout,
            "whoami": self.cmd_whoami,
            "get": self.cmd_get,
            "post": self.cmd_post,
            "quit": self.cmd_quit,
            "exit": self.cmd_quit,
        }
    
    def cmd_quit(self, args):
        raise EOFError()

    def cmd_login(self, args):
        if self.client.restore_session():
            return
        self.client.login()

    def cmd_logout(self, args):
        self.client.logout()
        print("Logged out.")

    def cmd_whoami(self, args):
        if self.client.check_auth():
            creds = self.client.load_credentials()
            if creds:
                print(f"Logged in as: {creds.get('username')}")
            else:
                print("Authenticated, but no stored username.")
        else:
            print("Not authenticated.")

    def cmd_get(self, args):
        if not args:
            print("Usage: get <endpoint>")
            return
        endpoint = args[0]
        response = self.client.get(endpoint)
        print(response.status_code)
        if response.text:
            print(response.text)

    def cmd_post(self, args):
        if len(args) < 2:
            print("Usage: post <endpoint> <json_data>")
            return
        endpoint = args[0]
        data = json.loads(args[1])
        response = self.client.post(endpoint, json=data)
        print(response.status_code)
        if response.text:
            print(response.text)

    def run(self):
        print("API CLI. Commands: login, logout, whoami, get <endpoint>, post <endpoint> <json>")
        while True:
            try:
                cmd = input("> ").strip()
                if not cmd:
                    continue
                if cmd in ("exit", "quit"):
                    break
                parts = cmd.split(maxsplit=1)
                command = parts[0]
                args = parts[1].split() if len(parts) > 1 else []
                if command in self.commands:
                    self.commands[command](args)
                else:
                    print(f"Unknown command: {command}")
            except EOFError:
                break
            except KeyboardInterrupt:
                print()
                break


if __name__ == "__main__":
    import sys
    url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
    cli = CLI(url)
    cli.run()