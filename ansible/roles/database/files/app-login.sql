-- Creates the login of local.friends and hands it its database. Safe to run again.
-- sqlcmd fills in $(APP_USER), $(APP_PASSWORD) and $(APP_DATABASE) from the environment.
SET NOCOUNT ON;
SET XACT_ABORT ON;
DECLARE @user sysname = N'$(APP_USER)', @password nvarchar(128) = N'$(APP_PASSWORD)', @database sysname = N'$(APP_DATABASE)';
DECLARE @quoted nvarchar(300) = N'N''' + REPLACE(@password, N'''', N'''''') + N'''';
DECLARE @sql nvarchar(max);

IF DB_ID(@database) IS NULL
BEGIN
    SET @sql = N'CREATE DATABASE ' + QUOTENAME(@database);
    EXEC (@sql);
END

IF SUSER_ID(@user) IS NULL
    SET @sql = N'CREATE LOGIN ' + QUOTENAME(@user) + N' WITH PASSWORD = ' + @quoted;
ELSE
    SET @sql = N'ALTER LOGIN ' + QUOTENAME(@user) + N' WITH PASSWORD = ' + @quoted;
EXEC (@sql);

-- ALTER USER connects a user that came with a restored backup to the login of this server
SET @sql = N'USE ' + QUOTENAME(@database) + N';
IF USER_ID(@name) IS NULL CREATE USER ' + QUOTENAME(@user) + N' FOR LOGIN ' + QUOTENAME(@user) + N';
ELSE ALTER USER ' + QUOTENAME(@user) + N' WITH LOGIN = ' + QUOTENAME(@user) + N';
ALTER ROLE db_owner ADD MEMBER ' + QUOTENAME(@user) + N';';
EXEC sp_executesql @sql, N'@name sysname', @name = @user;
