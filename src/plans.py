from math import ceil

from cost_model import calculate_cost


def table_pages(cardinality, record_size, page_size):
    return ceil((cardinality * record_size) / page_size)


def common_scan_ios(metadata):
    users_pages = table_pages(
        metadata["users_card"],
        metadata["user_size"],
        metadata["page_size"],
    )
    posts_pages = table_pages(
        metadata["posts_card"],
        metadata["post_size"],
        metadata["page_size"],
    )
    return users_pages + posts_pages


class ShipWholeTable:
    name = "Ship Whole Posts Table"

    def estimate(self, metadata, cost, selectivity=None):
        # Naive plan:
        # 1. SiteB scan toàn bộ Posts.
        # 2. Ship toàn bộ Posts sang SiteA.
        # 3. SiteA scan Users và join.
        cpu = (
            metadata["users_card"]        # scan Users
            + metadata["users_card"]      # build hash table for Users
            + metadata["posts_card"]      # scan Posts
            + metadata["posts_card"]      # probe hash table
        )

        ios = common_scan_ios(metadata)
        msgs = 1
        bytes_sent = metadata["posts_card"] * metadata["post_size"]

        cost_result = calculate_cost(
            cpu_inst=cpu,
            ios=ios,
            msgs=msgs,
            bytes_sent=bytes_sent,
            cost=cost,
        )

        return {
            "plan": self.name,
            "cpu": cpu,
            "ios": ios,
            "msgs": msgs,
            "bytes": bytes_sent,
            "filtered_users": None,
            "matched_posts": metadata["posts_card"],
            "explanation": "Gửi toàn bộ bảng Posts từ SiteB sang SiteA rồi join tại SiteA.",
            **cost_result,
        }


class SemiJoin:
    name = "Semi Join"

    def estimate(self, metadata, cost, selectivity):
        # Semi-Join:
        # 1. SiteA lọc Users.
        # 2. SiteA gửi user_id của Users sau lọc sang SiteB.
        # 3. SiteB lọc Posts bằng tập user_id.
        # 4. SiteB chỉ gửi matching Posts về SiteA.
        filtered_users = int(metadata["users_card"] * selectivity)
        matched_posts = min(
            metadata["posts_card"],
            filtered_users * metadata["avg_posts_per_selected_user"],
        )

        cpu = (
            metadata["users_card"]        # scan/filter Users
            + filtered_users              # project/build join keys
            + metadata["posts_card"]      # scan/probe Posts
            + matched_posts               # final join/serialize matched Posts
        )

        ios = common_scan_ios(metadata)
        msgs = 2

        bytes_user_ids = filtered_users * metadata["user_id_size"]
        bytes_posts = matched_posts * metadata["post_size"]
        bytes_sent = bytes_user_ids + bytes_posts

        cost_result = calculate_cost(
            cpu_inst=cpu,
            ios=ios,
            msgs=msgs,
            bytes_sent=bytes_sent,
            cost=cost,
        )

        return {
            "plan": self.name,
            "cpu": cpu,
            "ios": ios,
            "msgs": msgs,
            "bytes": bytes_sent,
            "filtered_users": filtered_users,
            "matched_posts": matched_posts,
            "bytes_user_ids": bytes_user_ids,
            "bytes_posts": bytes_posts,
            "explanation": "Lọc Users tại SiteA, gửi join keys sang SiteB, chỉ gửi matching Posts về SiteA.",
            **cost_result,
        }


class ParallelSemiJoin:
    name = "Parallel Semi Join"

    def estimate(self, metadata, cost, selectivity):
        # Extension plan:
        # Chia Posts thành nhiều partition xử lý song song.
        # Total cost có thể cao hơn vì nhiều messages hơn.
        # Response time có thể thấp hơn vì có parallelism.
        filtered_users = int(metadata["users_card"] * selectivity)
        matched_posts = min(
            metadata["posts_card"],
            filtered_users * metadata["avg_posts_per_selected_user"],
        )

        parallel_factor = 4

        cpu = (
            metadata["users_card"]
            + filtered_users
            + metadata["posts_card"]
            + matched_posts
        )

        ios = common_scan_ios(metadata)
        msgs = 2 * parallel_factor

        bytes_user_ids = filtered_users * metadata["user_id_size"] * parallel_factor
        bytes_posts = matched_posts * metadata["post_size"]
        bytes_sent = bytes_user_ids + bytes_posts

        cost_result = calculate_cost(
            cpu_inst=cpu,
            ios=ios,
            msgs=msgs,
            bytes_sent=bytes_sent,
            cost=cost,
        )

        return {
            "plan": self.name,
            "cpu": cpu,
            "ios": ios,
            "msgs": msgs,
            "bytes": bytes_sent,
            "filtered_users": filtered_users,
            "matched_posts": matched_posts,
            "bytes_user_ids": bytes_user_ids,
            "bytes_posts": bytes_posts,
            "parallel_factor": parallel_factor,
            "explanation": "Semi-Join có xử lý song song trên các partition của Posts.",
            **cost_result,
        }
