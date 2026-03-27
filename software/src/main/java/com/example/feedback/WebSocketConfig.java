package com.example.feedback;

import org.springframework.context.annotation.Configuration;
import org.springframework.messaging.simp.config.MessageBrokerRegistry;
import org.springframework.web.socket.config.annotation.*;

/**
 * WebSocket 配置：开启 STOMP，前端可以通过 /ws-endpoint 建立连接，
 * 并订阅 /topic/** 主题进行实时消息推送。
 */
@Configuration
@EnableWebSocketMessageBroker
public class WebSocketConfig implements WebSocketMessageBrokerConfigurer {

    @Override
    public void configureMessageBroker(MessageBrokerRegistry config) {
        // 开启一个简单的内存消息代理，前端可以通过 /topic 前缀订阅消息
        config.enableSimpleBroker("/topic");
        // 应用层前缀，若前端要发消息给后台（一般不需要），发到 /app 开头
        config.setApplicationDestinationPrefixes("/app");
    }

    @Override
    public void registerStompEndpoints(StompEndpointRegistry registry) {
        // 指定一个 WebSocket 端点，前端 JS/Java客户端可以用 SockJS 连接
        registry.addEndpoint("/ws-endpoint")
                .setAllowedOriginPatterns("*")
                .withSockJS();
    }
}
