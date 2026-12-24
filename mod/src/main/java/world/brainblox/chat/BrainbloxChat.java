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
import net.minecraft.network.chat.Component;

/**
 * /ask &lt;question&gt; sends the question to Brainblox running on this computer (serve.mjs on localhost:8000,
 * started by the Brainblox installer) and prints the AI's answer in chat. Nothing leaves the computer.
 * The last few questions and answers are sent along, so follow-up questions work.
 */
public class BrainbloxChat implements ClientModInitializer {
    static final URI CHAT = URI.create(System.getProperty("brainblox.chat", "http://localhost:8000/chat"));
    static final String START = "curl -fsSL https://brainblox.world/mc.sh | bash";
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
                say(Component.literal("Brainblox is not running on this computer. Start it in a terminal with: " + START).withStyle(ChatFormatting.RED));
            } catch (Exception e) {
                say(Component.literal("Could not reach the AI: " + e.getClass().getSimpleName()).withStyle(ChatFormatting.RED));
            } finally {
                busy = false;
            }
        });
    }
}
