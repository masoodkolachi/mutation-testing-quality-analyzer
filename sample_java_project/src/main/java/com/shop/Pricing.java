package com.shop;

public class Pricing {
    public static double discount(double total, boolean member) {
        if (total >= 100) {
            return member ? total * 0.8 : total * 0.9;
        }
        return total;
    }

    public static int shipping(int weightKg) {
        if (weightKg > 10) {
            return 20;
        }
        return 5;
    }
}
