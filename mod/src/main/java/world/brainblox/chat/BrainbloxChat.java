package world.brainblox.chat;

import static net.fabricmc.fabric.api.client.command.v2.ClientCommandManager.argument;
import static net.fabricmc.fabric.api.client.command.v2.ClientCommandManager.literal;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.brigadier.arguments.StringArgumentType;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.net.ConnectException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.command.v2.ClientCommandRegistrationCallback;
import net.minecraft.ChatFormatting;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.ClickEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.HoverEvent;
import net.minecraft.network.chat.Style;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;

/**
 * /tx tells you which byte of the model the block you look at is, and gives a link to the Solana Edgenet
 * transaction that holds it (the transactions of the Lite model ship inside the mod, in brainblox/lite.txt).
 *
 * /ask &lt;question&gt; sends the question to Brainblox running on this computer (serve.mjs on localhost:8000,
 * started by the Brainblox installer) and prints the AI's answer in chat. Nothing leaves the computer.
 * The last few questions and answers are sent along, so follow-up questions work.
 */
public class BrainbloxChat implements ClientModInitializer {
    static final URI CHAT = URI.create(System.getProperty("brainblox.chat", "http://localhost:8000/chat"));
    static final String START = "node ~/brainblox/serve.mjs ~/brainblox/model.gguf (the first time: curl -fsSL https://brainblox.world/play.sh | bash)";
    static final HttpClient HTTP = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(3)).build();
    static final List<JsonObject> HISTORY = new ArrayList<>();
    static volatile boolean busy;

    @Override
    public void onInitializeClient() {
        ClientCommandRegistrationCallback.EVENT.register((dispatcher, registry) -> dispatcher.register(
            literal("ask")
                .executes(ctx -> { say(Component.literal("Ask the AI something, like: /ask what is this world?").withStyle(ChatFormatting.GRAY)); return 1; })
                .then(argument("question", StringArgumentType.greedyString()).executes(ctx -> {
                    ask(StringArgumentType.getString(ctx, "question"));
                    return 1;
                }))));
        ClientCommandRegistrationCallback.EVENT.register((dispatcher, registry) -> dispatcher.register(
            literal("tx").executes(ctx -> { tx(); return 1; })));
    }

    // ---------- /tx ----------
    static final int W = 320, H = 288, GAP = 6, CHUNK = W * H;
    static final String EXPLORER = "https://explorer.solana.com/tx/%s?cluster=edgenet";
    static long size; static int pieceSize, cols; static String[] txs;

    static synchronized boolean loadTxs() {
        if (txs != null) return true;
        try (var in = BrainbloxChat.class.getResourceAsStream("/brainblox/lite.txt");
             var r = new BufferedReader(new InputStreamReader(in, StandardCharsets.UTF_8))) {
            r.readLine();                                            // comment line
            String[] head = r.readLine().trim().split(" ");
            size = Long.parseLong(head[0]); pieceSize = Integer.parseInt(head[2]); cols = Integer.parseInt(head[3]);
            txs = r.lines().map(String::trim).filter(l -> !l.isEmpty()).toArray(String[]::new);
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    /** The byte of the model at world column (x, z), or -1 on a path or outside the model. Same layout as gguf2world.py. */
    static long byteAt(int x, int z) {
        if (x < GAP || z < GAP) return -1;
        int cx = (x - GAP) / (W + GAP), lx = (x - GAP) % (W + GAP), cz = (z - GAP) / (H + GAP), lz = (z - GAP) % (H + GAP);
        if (cx >= cols || lx >= W || lz >= H) return -1;
        long k = (long) (cz * cols + cx) * CHUNK + (long) lz * W + lx;
        return k < size ? k : -1;
    }

    static void tx() {
        Minecraft mc = Minecraft.getInstance();
        if (!loadTxs()) { say(Component.literal("Could not read the transaction list in the mod.").withStyle(ChatFormatting.RED)); return; }
        HitResult hit = mc.hitResult;
        if (!(hit instanceof BlockHitResult bh) || hit.getType() != HitResult.Type.BLOCK) {
            say(Component.literal("Look at a block, then type /tx.").withStyle(ChatFormatting.GRAY)); return;
        }
        BlockPos p = bh.getBlockPos();
        long k = byteAt(p.getX(), p.getZ());
        if (k < 0) { say(Component.literal("That is a path, not a byte of the model.").withStyle(ChatFormatting.GRAY)); return; }
        int piece = (int) (k / pieceSize);
        String id = piece < txs.length ? txs[piece] : null;
        String chunk = String.format("%,d", k / CHUNK + 1);
        say(Component.literal(String.format("Byte #%,d", k)).withStyle(ChatFormatting.YELLOW)
            .append(Component.literal(String.format(" · chunk %s · piece %,d of %,d", chunk, piece + 1, txs.length)).withStyle(ChatFormatting.GRAY)));
        if (id == null) return;
        String url = String.format(EXPLORER, id);
        say(Component.literal("tx " + id.substring(0, 10) + "…" + id.substring(id.length() - 8) + "  ").withStyle(ChatFormatting.WHITE)
            .append(Component.literal("[open on the explorer]").withStyle(Style.EMPTY.withColor(ChatFormatting.AQUA).withUnderlined(true)
                .withClickEvent(new ClickEvent(ClickEvent.Action.OPEN_URL, url))
                .withHoverEvent(new HoverEvent(HoverEvent.Action.SHOW_TEXT, Component.literal(url))))));
    }

    static void say(Component c) {
        Minecraft mc = Minecraft.getInstance();
        mc.execute(() -> mc.gui.getChat().addMessage(c));
    }

    static Component guide(String text) {
        return Component.literal("[guide] ").withStyle(ChatFormatting.LIGHT_PURPLE).append(Component.literal(text).withStyle(ChatFormatting.WHITE));
    }

    static void ask(String q) {
        if (busy) { say(Component.literal("Still thinking about the last question...").withStyle(ChatFormatting.GRAY)); return; }
        busy = true;
        say(Component.literal("[you] ").withStyle(ChatFormatting.YELLOW).append(Component.literal(q)));
        CompletableFuture.runAsync(() -> {
            try {
                JsonObject me = new JsonObject(); me.addProperty("role", "user"); me.addProperty("content", q);
                JsonArray messages = new JsonArray();
                synchronized (HISTORY) { HISTORY.forEach(messages::add); }
                messages.add(me);
                JsonObject body = new JsonObject(); body.add("messages", messages);
                HttpRequest req = HttpRequest.newBuilder(CHAT).timeout(Duration.ofSeconds(120))
                    .header("content-type", "application/json")
                    .POST(HttpRequest.BodyPublishers.ofString(body.toString())).build();
                HttpResponse<java.io.InputStream> res = HTTP.send(req, HttpResponse.BodyHandlers.ofInputStream());
                if (res.statusCode() != 200) {
                    say(Component.literal("The AI is not ready yet (" + res.statusCode() + "). Wait a moment and ask again.").withStyle(ChatFormatting.RED));
                    return;
                }
                StringBuilder answer = new StringBuilder();
                try (BufferedReader r = new BufferedReader(new InputStreamReader(res.body(), StandardCharsets.UTF_8))) {
                    for (String line; (line = r.readLine()) != null; ) {          // server-sent events: "data: {json}"
                        if (!line.startsWith("data:")) continue;
                        String data = line.substring(5).trim();
                        if (data.isEmpty() || data.equals("[DONE]")) continue;
                        try {
                            JsonObject delta = JsonParser.parseString(data).getAsJsonObject()
                                .getAsJsonArray("choices").get(0).getAsJsonObject().getAsJsonObject("delta");
                            if (delta != null && delta.has("content") && !delta.get("content").isJsonNull()) answer.append(delta.get("content").getAsString());
                        } catch (RuntimeException ignored) { }
                    }
                }
                String text = answer.toString().trim();
                if (text.isEmpty()) text = "(no answer)";
                say(guide(text));
                JsonObject ai = new JsonObject(); ai.addProperty("role", "assistant"); ai.addProperty("content", text);
                synchronized (HISTORY) {
                    HISTORY.add(me); HISTORY.add(ai);
                    while (HISTORY.size() > 8) HISTORY.remove(0);
                }
            } catch (ConnectException e) {
                say(Component.literal("The AI is not running on this computer. Start it in a terminal: " + START).withStyle(ChatFormatting.RED));
            } catch (Exception e) {
                say(Component.literal("Could not reach the AI: " + e.getClass().getSimpleName()).withStyle(ChatFormatting.RED));
            } finally {
                busy = false;
            }
        });
    }
}
