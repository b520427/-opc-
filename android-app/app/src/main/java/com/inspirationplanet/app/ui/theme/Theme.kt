package com.inspirationplanet.app.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

object PlanetColors {
    val PrimaryBlue = Color(0xFF236CF6)
    val PrimaryBlueDeep = Color(0xFF1958D6)
    val PrimaryBlueSoft = Color(0xFFEAF2FF)
    val SkyTop = Color(0xFFD9EBFF)
    val SkyMid = Color(0xFFEDF5FF)
    val CanvasBg = Color(0xFFF5F8FC)
    val SurfaceWhite = Color(0xFFFFFFFF)
    val SurfaceSubtle = Color(0xFFF2F6FB)
    val BorderHairline = Color(0xFFE5ECF5)
    val InkPrimary = Color(0xFF1C2A3A)
    val InkSecondary = Color(0xFF52647A)
    val InkMuted = Color(0xFF8393A6)
    val BadgeBlue = Color(0xFF1D9BF0)
    val FlameOrange = Color(0xFFFF6A1A)
    val FlameGold = Color(0xFFFFB224)
    val FlameCore = Color(0xFFFF3B1F)
    val SuccessGreen = Color(0xFF16A34A)
    val SuccessSoft = Color(0xFFECFDF3)
    val WarnAmber = Color(0xFFD97706)
    val WarnSoft = Color(0xFFFFFBEB)
    val DangerRed = Color(0xFFE53935)
    val DangerSoft = Color(0xFFFEF2F2)

    val TopAuraBrush = Brush.verticalGradient(
        colors = listOf(SkyTop, SkyMid, CanvasBg, CanvasBg)
    )

    val HeroCardBrush = Brush.linearGradient(
        colors = listOf(Color(0xFFE3F0FF), Color(0xFFD4E7FF), Color(0xFFEBF4FF))
    )

    val HeroCreateBrush = Brush.linearGradient(
        colors = listOf(Color(0xFFE6EEFF), Color(0xFFDCE7FF), Color(0xFFEEF3FF))
    )

    val HeroDiscussBrush = Brush.linearGradient(
        colors = listOf(Color(0xFFE4F4FF), Color(0xFFD6ECFF), Color(0xFFEBF7FF))
    )
}

private val LightColors = lightColorScheme(
    primary = PlanetColors.PrimaryBlue,
    onPrimary = Color.White,
    primaryContainer = PlanetColors.PrimaryBlueSoft,
    onPrimaryContainer = PlanetColors.PrimaryBlueDeep,
    secondary = Color(0xFF476996),
    onSecondary = Color.White,
    background = PlanetColors.CanvasBg,
    onBackground = PlanetColors.InkPrimary,
    surface = PlanetColors.SurfaceWhite,
    onSurface = PlanetColors.InkPrimary,
    surfaceVariant = PlanetColors.SurfaceSubtle,
    onSurfaceVariant = PlanetColors.InkSecondary,
    outline = PlanetColors.BorderHairline,
    error = PlanetColors.DangerRed
)

private val PlanetTypography = Typography(
    headlineMedium = TextStyle(
        fontSize = 22.sp,
        lineHeight = 28.sp,
        fontWeight = FontWeight.Bold,
        color = PlanetColors.InkPrimary
    ),
    titleLarge = TextStyle(
        fontSize = 18.sp,
        lineHeight = 24.sp,
        fontWeight = FontWeight.SemiBold,
        color = PlanetColors.InkPrimary
    ),
    titleMedium = TextStyle(
        fontSize = 16.sp,
        lineHeight = 22.sp,
        fontWeight = FontWeight.SemiBold,
        color = PlanetColors.InkPrimary
    ),
    bodyLarge = TextStyle(
        fontSize = 15.sp,
        lineHeight = 22.sp,
        fontWeight = FontWeight.Normal,
        color = PlanetColors.InkPrimary
    ),
    bodyMedium = TextStyle(
        fontSize = 14.sp,
        lineHeight = 20.sp,
        fontWeight = FontWeight.Normal,
        color = PlanetColors.InkSecondary
    ),
    labelMedium = TextStyle(
        fontSize = 12.sp,
        lineHeight = 16.sp,
        fontWeight = FontWeight.Medium,
        color = PlanetColors.InkSecondary
    ),
    labelSmall = TextStyle(
        fontSize = 11.sp,
        lineHeight = 14.sp,
        fontWeight = FontWeight.Medium,
        color = PlanetColors.InkMuted
    )
)

@Composable
fun InspirationPlanetTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = LightColors,
        typography = PlanetTypography,
        content = content
    )
}
