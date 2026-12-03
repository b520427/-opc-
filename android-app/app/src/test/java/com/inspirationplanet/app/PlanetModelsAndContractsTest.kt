package com.inspirationplanet.app

import com.google.gson.Gson
import com.inspirationplanet.app.data.AssetResolver
import com.inspirationplanet.app.data.HomeFeedResponse
import com.inspirationplanet.app.data.PlanetApiClient
import com.inspirationplanet.app.data.PostDetailResponse
import com.inspirationplanet.app.data.PostDraft
import com.inspirationplanet.app.data.SessionStore
import com.inspirationplanet.app.data.WorkDraft
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test

class PlanetModelsAndContractsTest {
    private val gson = Gson()

    @Test
    fun parsesHomeFeedContract() {
        val json = """
            {
              "mode": "hot",
              "rank": "hot",
              "days": 7,
              "announcements": [
                {"id":"ann-1","title":"发现校园 AI 新玩法","line1":"发现校园","line2":"AI 新玩法","copyLines":["试用","分享"],"artKey":"hero","actionType":"profile-plaza","actionLabel":"探索精选作品","theme":"discover"}
              ],
              "hotDiscussions": [
                {"id":"p1","title":"招新海报上，二维码应该留多大？","kind":"观点评价","ref_work_id":"poster","likes_base":28,"created_at":1796190538960}
              ],
              "works": [
                {"id":"field","title":"石迹手记","shortDesc":"把野外观察整理成地质实习表","college":"地球科学学院","workType":"智能体","coverKey":"field","metrics":{"heat7d":146,"users30d":318,"ratingAvg":4.7},"viewer":{"liked":true,"saved":false}}
              ]
            }
        """.trimIndent()
        val parsed = gson.fromJson(json, HomeFeedResponse::class.java)
        assertEquals("hot", parsed.mode)
        assertEquals(1, parsed.announcements.size)
        assertEquals("发现校园", parsed.announcements.first().line1)
        assertEquals("poster", parsed.hotDiscussions.first().refWorkId)
        assertEquals(28, parsed.hotDiscussions.first().likesBase)
        assertEquals("石迹手记", parsed.works.first().title)
        assertTrue(parsed.works.first().viewer.liked)
    }

    @Test
    fun parsesNestedCommentsContract() {
        val json = """
            {
              "post": {
                "id": "p1",
                "title": "招新海报讨论",
                "likes": 28,
                "commentCount": 2,
                "comments": [
                  {
                    "id": "r1",
                    "content": "留四厘米",
                    "likes": 12,
                    "viewerLiked": true,
                    "replies": [
                      {"id": "r1-1", "parentId": "r1", "content": "收到", "likes": 3, "viewerLiked": false}
                    ]
                  }
                ]
              }
            }
        """.trimIndent()
        val parsed = gson.fromJson(json, PostDetailResponse::class.java)
        assertEquals("p1", parsed.post.id)
        assertEquals(1, parsed.post.comments.size)
        assertEquals(1, parsed.post.comments.first().replies.size)
        assertEquals("r1", parsed.post.comments.first().replies.first().parentId)
    }

    @Test
    fun normalizesBaseUrlAndMediaUrls() {
        assertEquals("http://192.168.1.10:8000", SessionStore.normalizeUrl("192.168.1.10:8000/"))
        assertEquals("https://api.example.edu.cn", SessionStore.normalizeUrl("https://api.example.edu.cn/"))
        assertEquals(
            "http://10.0.2.2:8000/uploads/a.png",
            AssetResolver.resolveMediaUrl("http://10.0.2.2:8000/", "/uploads/a.png")
        )
    }

    @Test
    fun detectsEmptyAndNonEmptyDrafts() {
        assertFalse(WorkDraft().isNotEmpty)
        assertTrue(WorkDraft(title = "新作品").isNotEmpty)
        assertFalse(PostDraft().isNotEmpty)
        assertTrue(PostDraft(content = "组队").isNotEmpty)
    }

    @Test
    fun liveBackendContractRoundTrip() = runBlocking {
        var token = ""
        val client = PlanetApiClient(
            baseUrlProvider = { "http://127.0.0.1:8000" },
            tokenProvider = { token }
        )
        val healthy = runCatching { client.health().status == "ok" }.getOrDefault(false)
        assumeTrue("Local backend at 127.0.0.1:8000 is not running; skip live contract check", healthy)

        val login = client.login("xiaoman", "student123")
        assertTrue(login.accessToken.isNotBlank())
        assertEquals("xiaoman", login.user.username)
        assertTrue(login.user.studentVerified)
        assertEquals("none", login.user.verifiedBadge)
        token = login.accessToken

        val meta = client.metaOptions()
        assertTrue(meta.colleges.isNotEmpty())
        assertTrue(meta.workTypes.isNotEmpty())

        val feed = client.homeFeed(mode = "hot", rank = "hot", days = 7)
        assertTrue(feed.announcements.isNotEmpty())
        assertTrue(feed.works.isNotEmpty())
        val rankFeed = client.homeFeed(mode = "rank", rank = "rise", days = 30)
        assertEquals("rank", rankFeed.mode)
        val newFeed = client.homeFeed(mode = "new")
        assertEquals("new", newFeed.mode)
        val firstWorkId = feed.works.first().id

        val workDetail = client.workDetail(firstWorkId)
        assertEquals(firstWorkId, workDetail.work.id)
        assertTrue(workDetail.work.title.isNotBlank())

        val works = client.listWorks(q = "", workType = "", sort = "hot", days = 7)
        assertTrue(works.items.isNotEmpty())
        val filteredWorks = client.listWorks(q = "", workType = "智能体", sort = "rise", days = 30)
        assertTrue(filteredWorks.items.all { it.workType == "智能体" })

        val hot = client.searchHot()
        assertTrue(hot.hot.isNotEmpty())

        val posts = client.listPosts()
        assertTrue(posts.items.isNotEmpty())
        val postDetail = client.postDetail(posts.items.first().id)
        assertEquals(posts.items.first().id, postDetail.post.id)

        val threads = client.messageThreads()
        assertTrue(threads.threads.isNotEmpty())
        val firstPeer = threads.threads.first().peer
        val messages = client.threadMessages(firstPeer.id)
        assertEquals(firstPeer.id, messages.peer.id)
        assertNotNull(messages.messages)

        val overview = client.meOverview()
        assertEquals("xiaoman", overview.user.username)

        val certs = client.certificationsMe()
        assertTrue(certs.studentVerified)
        assertEquals("none", certs.verifiedBadge)

        client.logout()
    }
}
