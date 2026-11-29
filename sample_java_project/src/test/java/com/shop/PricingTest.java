package com.shop;

import static org.junit.jupiter.api.Assertions.assertEquals;
import org.junit.jupiter.api.Test;

class PricingTest {
    @Test
    void memberGetsTwentyPercent() {
        assertEquals(160.0, Pricing.discount(200, true), 0.001);
    }

    @Test
    void shippingHeavy() {
        assertEquals(20, Pricing.shipping(50));
    }
}
