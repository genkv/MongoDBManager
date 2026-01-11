from pymongo import MongoClient
from pymongo import errors
from bson.objectid import ObjectId
from pathlib import Path
import urllib.parse
import json

class MongoDBManager:
    def __init__(self):
        """
        初始化连接
        """
        self.reconnect()

    @staticmethod
    def read_credentials():
        current_file_path = Path(__file__).resolve()
        current_dir = current_file_path.parent
        print(f"当前脚本所在目录: {current_dir}")
        cred_path = current_dir / 'credentials.json'

        with open(cred_path, 'r') as f:
            cred = json.load(f)
        return cred

    # --- Create (增) ---
    def insert_one(self, env, collection_name, data_dict):
        """插入单条数据，data_dict 就像普通 python 字典"""
        result = self.client[env][collection_name].insert_one(data_dict)
        return str(result.inserted_id)

    def insert_many(self, env, collection_name, data_list):
        """批量插入"""
        result = self.client[env][collection_name].insert_many(data_list)
        return result.inserted_ids

    # --- Read (查) ---
    def find_all(self, env, collection_name, query=None, limit=10):
        """
        根据条件查询，返回字典列表
        query: 类似 {"name": "Alice"}
        """
        if query is None:
            query = {}
        cursor = self.client[env][collection_name].find(query).limit(limit)
        return list(cursor)

    def find_by_id(self, env, collection_name, doc_id):
        """根据 _id 查询"""
        return self.client[env][collection_name].find_one({"_id": ObjectId(doc_id)})

    # --- Update (改) ---
    def update_one(self, env, collection_name, query, new_values):
        """
        更新单条匹配的数据
        new_values: 传入字典，例如 {"age": 30}
        """
        # 使用 $set 确保只更新指定字段，而不覆盖整个文档
        result = self.client[env][collection_name].update_one(query, {"$set": new_values})
        return result.modified_count

    # --- Delete (删) ---
    def delete_one(self, env, collection_name, query):
        """删除第一条匹配的数据"""
        result = self.client[env][collection_name].delete_one(query)
        return result.deleted_count

    def reconnect(self):
        cred_json = self.read_credentials()

        safe_username = urllib.parse.quote_plus(cred_json['username'])
        safe_password = urllib.parse.quote_plus(cred_json['password'])
        # 构建连接字符串 (注意：如果用户名密码包含特殊字符，建议使用 urllib.parse.quote_plus 编码)
        uri = f"mongodb://{safe_username}:{safe_password}@{cred_json['endpoint']}"
        
        self.client = MongoClient(uri)
        success, err = self.test_connection_success()
        if success:
            print(f"成功连接至: {cred_json['endpoint']}")
        else:
            print(f'连接失败。错误：{err}')
    
    def test_connection_success(self) -> tuple[bool, str]:
        if self.client is None:
            return False
        # try a simple find
        try:
            self.find_by_id('staging', 'registered_users', '6963b8a0cd09b80dd7de2b90')
            return True, ''
        except errors.OperationFailure as e:
            return False, str(e)